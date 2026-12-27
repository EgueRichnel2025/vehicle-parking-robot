# SPDX-License-Identifier: Apache-2.0
"""Supervisory controller for four synchronized wheel-lift cassettes.

Reference implementation for simulation and design iteration only. It is not
certified safety-control software and must not be connected to real hardware.
"""
from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict

WHEELS = ("FL", "FR", "RL", "RR")

class State(str, Enum):
    IDLE="IDLE"; DEPLOY="DEPLOY"; CONTACT="CONTACT"; LIFT="LIFT"
    VERIFY="VERIFY"; LOCK="LOCK"; READY="READY"; LOWER="LOWER"
    RETRACT="RETRACT"; RETRACTED="RETRACTED"; FAULT="FAULT"

@dataclass
class Sensors:
    deployed: Dict[str, bool] = field(default_factory=lambda: {w: False for w in WHEELS})
    contact: Dict[str, bool] = field(default_factory=lambda: {w: False for w in WHEELS})
    height_mm: Dict[str, float] = field(default_factory=lambda: {w: 0.0 for w in WHEELS})
    load_n: Dict[str, float] = field(default_factory=lambda: {w: 0.0 for w in WHEELS})
    lock_engaged: Dict[str, bool] = field(default_factory=lambda: {w: False for w in WHEELS})
    ground_support_confirmed: Dict[str, bool] = field(default_factory=lambda: {w: False for w in WHEELS})
    height_valid: Dict[str, bool] = field(default_factory=lambda: {w: True for w in WHEELS})
    load_valid: Dict[str, bool] = field(default_factory=lambda: {w: True for w in WHEELS})
    brakes_applied: bool = True
    emergency_stop: bool = False

class LiftSupervisor:
    """Coordinates four cassettes; each cassette's two arms are mechanically paired."""
    def __init__(self, target_mm=40.0, height_tolerance_mm=1.0,
                 load_min_n=500.0, load_max_n=9000.0,
                 stall_timeout_s=0.6, min_progress_mm=0.05,
                 max_height_rate_mm_s=8.0, load_release_max_n=250.0,
                 deploy_timeout_s=3.0, contact_timeout_s=3.0,
                 lock_timeout_s=1.0, lower_timeout_s=15.0,
                 lower_lock_release_timeout_s=0.5,
                 lower_stall_timeout_s=0.8, retract_timeout_s=3.0):
        self.state=State.IDLE
        self.target_mm=float(target_mm)
        self.height_tolerance_mm=float(height_tolerance_mm)
        self.load_min_n=float(load_min_n); self.load_max_n=float(load_max_n)
        self.stall_timeout_s=float(stall_timeout_s)
        self.min_progress_mm=float(min_progress_mm)
        self.max_height_rate_mm_s=float(max_height_rate_mm_s)
        if any(not math.isfinite(v) or v <= 0.0 for v in (
                self.target_mm, self.height_tolerance_mm, self.load_min_n,
                self.load_max_n, self.stall_timeout_s, self.min_progress_mm,
                self.max_height_rate_mm_s)):
            raise ValueError("lift travel, tolerance, load and watchdog settings must be finite and positive")
        if self.height_tolerance_mm >= self.target_mm or self.load_max_n <= self.load_min_n:
            raise ValueError("lift tolerance must be below target and maximum load above minimum")
        self.load_release_max_n=float(load_release_max_n)
        self.deploy_timeout_s=float(deploy_timeout_s)
        self.contact_timeout_s=float(contact_timeout_s)
        self.lock_timeout_s=float(lock_timeout_s)
        self.lower_timeout_s=float(lower_timeout_s)
        self.lower_lock_release_timeout_s=float(lower_lock_release_timeout_s)
        self.lower_stall_timeout_s=float(lower_stall_timeout_s)
        self.retract_timeout_s=float(retract_timeout_s)
        if any(not math.isfinite(v) or v <= 0.0 for v in (
                self.deploy_timeout_s, self.contact_timeout_s, self.lock_timeout_s,
                self.lower_timeout_s, self.lower_lock_release_timeout_s,
                self.lower_stall_timeout_s, self.retract_timeout_s)):
            raise ValueError("lowering and retraction timeouts must be finite and positive")
        if not (0.0 < self.load_release_max_n < self.load_min_n):
            raise ValueError("load_release_max_n must be positive and below load_min_n")
        self.fault_reason=""
        self.drive_permit=False
        self.commands={w: {"deploy":False,"lift_mm":0.0,"lock":False,
                           "hold_brake":True,"stop":False} for w in WHEELS}
        self.events=[]
        self._last_height=None
        self._stall_s={w:0.0 for w in WHEELS}
        self._deploy_elapsed_s=0.0
        self._contact_elapsed_s=0.0
        self._lock_elapsed_s=0.0
        self._lower_elapsed_s=0.0
        self._lower_unlock_wait_s=0.0
        self._lower_stall_s={w:0.0 for w in WHEELS}
        self._lower_last_height=None
        self._retract_elapsed_s=0.0

    def fault(self, reason):
        if self.state == State.FAULT:
            return
        self.state=State.FAULT
        self.fault_reason=reason
        self.drive_permit=False
        # Stop motion but preserve deployment, lift targets and any engaged
        # mechanical locks. Never request retraction as a generic fault action.
        for w,c in self.commands.items():
            c.update(hold_brake=True, stop=True)
        self.events.append("FAULT: "+reason)

    def _all(self, mapping):
        return all(mapping.get(w, False) for w in WHEELS)

    def _height_spread(self, s):
        vals=[s.height_mm[w] for w in WHEELS]
        return max(vals)-min(vals)

    def _validate_sensors(self, s, dt):
        required_maps = (
            "deployed", "contact", "height_mm", "load_n", "lock_engaged",
            "ground_support_confirmed", "height_valid", "load_valid",
        )
        for name in required_maps:
            mapping = getattr(s, name, None)
            if not isinstance(mapping, dict) or any(w not in mapping for w in WHEELS):
                self.fault(f"télémétrie incomplète: {name}")
                return False
        for w in WHEELS:
            if not s.height_valid.get(w, False):
                self.fault(f"capteur de hauteur invalide sur {w}")
                return False
            if not s.load_valid.get(w, False):
                self.fault(f"capteur de charge invalide sur {w}")
                return False
            h=float(s.height_mm[w])
            load=float(s.load_n[w])
            if not math.isfinite(h) or not math.isfinite(load) or load < 0.0:
                self.fault(f"mesure non finie ou charge négative sur {w}")
                return False
            if not (-1.0 <= h <= self.target_mm+5.0):
                self.fault(f"hauteur physiquement incohérente sur {w}: {h:.2f} mm")
                return False
            if self._last_height is not None:
                delta=abs(h-self._last_height[w])
                allowed=self.max_height_rate_mm_s*max(dt,0.01)+0.5
                if delta > allowed:
                    self.fault(f"saut de mesure hauteur sur {w}: {delta:.2f} mm/{dt:.2f} s")
                    return False
        return True

    def _check_loads(self, s):
        for w in WHEELS:
            load=float(s.load_n[w])
            if not math.isfinite(load) or not (self.load_min_n <= load <= self.load_max_n):
                self.fault(f"charge hors seuil sur {w}: {load:.0f} N")
                return False
        return True

    def update(self, s: Sensors, dt=0.1):
        dt=float(dt)
        if not math.isfinite(dt) or dt <= 0.0:
            raise ValueError("dt must be finite and greater than zero")
        if self.state == State.FAULT:
            self.drive_permit=False
            return self.state
        if s.emergency_stop:
            self.fault("arrêt d'urgence")
            return self.state

        if self.state in (State.LIFT, State.VERIFY, State.LOCK, State.READY, State.LOWER, State.RETRACT):
            if not self._validate_sensors(s,dt):
                return self.state
            if self.state in (State.LOWER, State.RETRACT):
                self._last_height={w:float(s.height_mm[w]) for w in WHEELS}

        if self.state == State.IDLE:
            self.events.append("Cycle armé")
            self.state=State.DEPLOY

        if self.state == State.DEPLOY:
            self._deploy_elapsed_s += dt
            for w in WHEELS: self.commands[w]["deploy"]=True
            if self._all(s.deployed):
                self.events.append("Les 4 cassettes sont déployées")
                self._contact_elapsed_s=0.0
                self.state=State.CONTACT
            elif self._deploy_elapsed_s >= self.deploy_timeout_s:
                self.fault("expiration du délai de déploiement des quatre cassettes")

        elif self.state == State.CONTACT:
            self._contact_elapsed_s += dt
            if not self._all(s.contact):
                if self._contact_elapsed_s >= self.contact_timeout_s:
                    self.fault("expiration du délai de confirmation de contact des quatre pneus")
                return self.state
            self.events.append("Contact confirmé sur les 4 pneus")
            self._last_height={w:float(s.height_mm[w]) for w in WHEELS}
            self._stall_s={w:0.0 for w in WHEELS}
            self.state=State.LIFT

        elif self.state == State.LIFT:
            if not self._all(s.contact):
                self.fault("perte de contact sous un pneu pendant le levage")
                return self.state
            if not self._check_loads(s):
                return self.state

            # A stalled cassette is diagnosed before the general skew limit.
            for w in WHEELS:
                progress=float(s.height_mm[w])-self._last_height[w]
                if progress < self.min_progress_mm:
                    self._stall_s[w]+=dt
                else:
                    self._stall_s[w]=0.0
                if self._stall_s[w] >= self.stall_timeout_s:
                    self.fault(f"absence de progression / module bloqué: {w}")
                    return self.state
            spread=self._height_spread(s)
            if spread > self.height_tolerance_mm:
                self.fault(f"désynchronisation en cours de levage: {spread:.2f} mm")
                return self.state
            self._last_height={w:float(s.height_mm[w]) for w in WHEELS}
            for w in WHEELS:
                self.commands[w]["lift_mm"]=self.target_mm
            if min(s.height_mm[w] for w in WHEELS) >= self.target_mm:
                self.state=State.VERIFY

        elif self.state == State.VERIFY:
            spread=self._height_spread(s)
            if not self._all(s.contact):
                self.fault("perte de contact pendant la vérification finale")
            elif spread > self.height_tolerance_mm:
                self.fault(f"désynchronisation finale: {spread:.2f} mm")
            elif not self._check_loads(s):
                pass
            else:
                self.events.append("Hauteurs et charges dans les seuils")
                self.state=State.LOCK

        elif self.state == State.LOCK:
            self._lock_elapsed_s += dt
            for w in WHEELS: self.commands[w]["lock"]=True
            spread=self._height_spread(s)
            if not s.brakes_applied:
                self.fault("frein de maintien absent pendant le verrouillage")
            elif not self._all(s.contact):
                self.fault("perte de contact pendant le verrouillage")
            elif not self._check_loads(s):
                pass
            elif spread > self.height_tolerance_mm:
                self.fault(f"désynchronisation pendant verrouillage: {spread:.2f} mm")
            elif self._all(s.lock_engaged):
                self.events.append("4 verrous mécaniques confirmés")
                self.state=State.READY
                self.drive_permit=True
            elif self._lock_elapsed_s >= self.lock_timeout_s:
                self.fault("expiration du délai de confirmation des quatre verrous mécaniques")

        elif self.state == State.READY:
            spread=self._height_spread(s)
            if not s.brakes_applied:
                self.fault("frein de maintien absent en état READY")
            elif not self._all(s.contact):
                self.fault("perte de contact sous un pneu en état READY")
            elif not self._check_loads(s):
                pass
            elif spread > self.height_tolerance_mm or not self._all(s.lock_engaged):
                self.fault("perte de verrouillage ou désynchronisation en état READY")
            else:
                self.drive_permit=True
            for w in WHEELS: self.commands[w]["hold_brake"]=True

        elif self.state == State.LOWER:
            self.drive_permit=False
            if not s.brakes_applied:
                self.fault("frein de maintien absent pendant la descente")
                return self.state
            self._lower_elapsed_s += dt
            if self._lower_elapsed_s >= self.lower_timeout_s:
                self.fault("expiration du délai maximal de descente")
                return self.state
            for w in WHEELS:
                self.commands[w]["lock"]=False
                self.commands[w]["hold_brake"]=True
            # Never issue the lower target until all four mechanical locks
            # have positively reported disengaged.
            unlocked = self._all({w: not s.lock_engaged.get(w, True) for w in WHEELS})
            if not unlocked:
                self._lower_unlock_wait_s += dt
                if self._lower_unlock_wait_s >= self.lower_lock_release_timeout_s:
                    self.fault("verrou mécanique bloqué pendant la demande de descente")
                return self.state
            for w in WHEELS:
                self.commands[w]["lift_mm"]=0.0
            current_heights = {w: float(s.height_mm[w]) for w in WHEELS}
            if self._lower_last_height is None:
                self._lower_last_height = current_heights
            for w in WHEELS:
                progress = self._lower_last_height[w] - current_heights[w]
                if progress >= self.min_progress_mm:
                    self._lower_stall_s[w] = 0.0
                else:
                    self._lower_stall_s[w] += dt
                if self._lower_stall_s[w] >= self.lower_stall_timeout_s:
                    self.fault(f"absence de progression pendant la descente: {w}")
                    return self.state
            self._lower_last_height = current_heights
            support = self._all(s.ground_support_confirmed)
            near_zero = all(current_heights[w] <= self.height_tolerance_mm for w in WHEELS)
            unloaded = all(float(s.load_n[w]) <= self.load_release_max_n for w in WHEELS)
            if support and near_zero and unloaded:
                self.events.append("Véhicule reposé au sol; charge transférée hors des cassettes")
                self._retract_elapsed_s=0.0
                self.state=State.RETRACT

        elif self.state == State.RETRACT:
            self.drive_permit=False
            self._retract_elapsed_s += dt
            if not self._all(s.ground_support_confirmed):
                self.fault("perte de confirmation d'appui au sol pendant la rétraction")
                return self.state
            if any(float(s.load_n[w]) > self.load_release_max_n for w in WHEELS):
                self.fault("charge encore présente sur une cassette pendant la rétraction")
                return self.state
            for w in WHEELS:
                self.commands[w]["deploy"]=False
                self.commands[w]["lift_mm"]=0.0
                self.commands[w]["lock"]=False
                self.commands[w]["hold_brake"]=True
            if (self._all({w: not s.deployed.get(w, True) for w in WHEELS})
                    and self._all({w: not s.contact.get(w, True) for w in WHEELS})
                    and all(float(s.height_mm[w]) <= self.height_tolerance_mm for w in WHEELS)):
                self.events.append("Les 4 cassettes sont rétractées")
                self.state=State.RETRACTED
            elif self._retract_elapsed_s >= self.retract_timeout_s:
                self.fault("expiration du délai maximal de rétraction")

        elif self.state == State.RETRACTED:
            self.drive_permit=False
            for w in WHEELS:
                self.commands[w].update(deploy=False, lift_mm=0.0, lock=False,
                                        hold_brake=True, stop=False)

        return self.state

    def request_lower(self):
        if self.state != State.READY:
            raise RuntimeError("Descente refusée : robot non en état READY")
        self.drive_permit=False
        self.state=State.LOWER
        self._lower_elapsed_s=0.0
        self._lower_unlock_wait_s=0.0
        self._lower_stall_s={w:0.0 for w in WHEELS}
        self._lock_elapsed_s=0.0
        self._lower_last_height=(
            {w: float(self._last_height[w]) for w in WHEELS}
            if self._last_height is not None else None
        )
        for w in WHEELS:
            self.commands[w]["lock"]=False
            self.commands[w]["hold_brake"]=True
        self.events.append("Demande de descente acceptée")
