# SPDX-License-Identifier: Apache-2.0
"""Supervisory controller for four synchronized wheel-lift cassettes.

Reference implementation for simulation and design iteration only. It is not
certified safety-control software and must not be connected to real hardware.
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict

WHEELS = ("FL", "FR", "RL", "RR")

class State(str, Enum):
    IDLE="IDLE"; DEPLOY="DEPLOY"; CONTACT="CONTACT"; LIFT="LIFT"
    VERIFY="VERIFY"; LOCK="LOCK"; READY="READY"; LOWER="LOWER"
    RETRACT="RETRACT"; FAULT="FAULT"

@dataclass
class Sensors:
    deployed: Dict[str, bool] = field(default_factory=lambda: {w: False for w in WHEELS})
    contact: Dict[str, bool] = field(default_factory=lambda: {w: False for w in WHEELS})
    height_mm: Dict[str, float] = field(default_factory=lambda: {w: 0.0 for w in WHEELS})
    load_n: Dict[str, float] = field(default_factory=lambda: {w: 0.0 for w in WHEELS})
    lock_engaged: Dict[str, bool] = field(default_factory=lambda: {w: False for w in WHEELS})
    height_valid: Dict[str, bool] = field(default_factory=lambda: {w: True for w in WHEELS})
    load_valid: Dict[str, bool] = field(default_factory=lambda: {w: True for w in WHEELS})
    brakes_applied: bool = True
    emergency_stop: bool = False

class LiftSupervisor:
    """Coordinates four cassettes; each cassette's two arms are mechanically paired."""
    def __init__(self, target_mm=40.0, height_tolerance_mm=1.0,
                 load_min_n=500.0, load_max_n=9000.0,
                 stall_timeout_s=0.6, min_progress_mm=0.05,
                 max_height_rate_mm_s=8.0):
        self.state=State.IDLE
        self.target_mm=float(target_mm)
        self.height_tolerance_mm=float(height_tolerance_mm)
        self.load_min_n=float(load_min_n); self.load_max_n=float(load_max_n)
        self.stall_timeout_s=float(stall_timeout_s)
        self.min_progress_mm=float(min_progress_mm)
        self.max_height_rate_mm_s=float(max_height_rate_mm_s)
        self.fault_reason=""
        self.drive_permit=False
        self.commands={w: {"deploy":False,"lift_mm":0.0,"lock":False,
                           "hold_brake":True,"stop":False} for w in WHEELS}
        self.events=[]
        self._last_height=None
        self._stall_s={w:0.0 for w in WHEELS}

    def fault(self, reason):
        if self.state == State.FAULT:
            return
        self.state=State.FAULT
        self.fault_reason=reason
        self.drive_permit=False
        # Stop all axes and retain any already-engaged mechanical locks.
        for w,c in self.commands.items():
            c.update(deploy=False, hold_brake=True, stop=True)
        self.events.append("FAULT: "+reason)

    def _all(self, mapping):
        return all(mapping.get(w, False) for w in WHEELS)

    def _height_spread(self, s):
        vals=[s.height_mm[w] for w in WHEELS]
        return max(vals)-min(vals)

    def _validate_sensors(self, s, dt):
        for w in WHEELS:
            if not s.height_valid.get(w, False):
                self.fault(f"capteur de hauteur invalide sur {w}")
                return False
            if not s.load_valid.get(w, False):
                self.fault(f"capteur de charge invalide sur {w}")
                return False
            h=float(s.height_mm[w])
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
            if not (self.load_min_n <= load <= self.load_max_n):
                self.fault(f"charge hors seuil sur {w}: {load:.0f} N")
                return False
        return True

    def update(self, s: Sensors, dt=0.1):
        dt=max(float(dt),0.01)
        if self.state == State.FAULT:
            self.drive_permit=False
            return self.state
        if s.emergency_stop:
            self.fault("arrêt d'urgence")
            return self.state

        if self.state in (State.LIFT, State.VERIFY, State.LOCK, State.READY):
            if not self._validate_sensors(s,dt):
                return self.state

        if self.state == State.IDLE:
            self.events.append("Cycle armé")
            self.state=State.DEPLOY

        if self.state == State.DEPLOY:
            for w in WHEELS: self.commands[w]["deploy"]=True
            if self._all(s.deployed):
                self.events.append("Les 4 cassettes sont déployées")
                self.state=State.CONTACT

        elif self.state == State.CONTACT:
            if not self._all(s.contact):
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
            if spread > self.height_tolerance_mm:
                self.fault(f"désynchronisation finale: {spread:.2f} mm")
            elif not self._check_loads(s):
                pass
            else:
                self.events.append("Hauteurs et charges dans les seuils")
                self.state=State.LOCK

        elif self.state == State.LOCK:
            for w in WHEELS: self.commands[w]["lock"]=True
            spread=self._height_spread(s)
            if spread > self.height_tolerance_mm:
                self.fault(f"désynchronisation pendant verrouillage: {spread:.2f} mm")
            elif self._all(s.lock_engaged):
                self.events.append("4 verrous mécaniques confirmés")
                self.state=State.READY
                self.drive_permit=True

        elif self.state == State.READY:
            spread=self._height_spread(s)
            if spread > self.height_tolerance_mm or not self._all(s.lock_engaged):
                self.fault("perte de verrouillage ou désynchronisation en état READY")
            else:
                self.drive_permit=True
            for w in WHEELS: self.commands[w]["hold_brake"]=True

        elif self.state in (State.LOWER, State.RETRACT):
            self.drive_permit=False

        return self.state

    def request_lower(self):
        if self.state != State.READY:
            raise RuntimeError("Descente refusée : robot non en état READY")
        self.drive_permit=False
        self.state=State.LOWER
        for w in WHEELS:
            self.commands[w]["lock"]=False
            self.commands[w]["hold_brake"]=True
        self.events.append("Demande de descente acceptée")
