#!/usr/bin/env python3
"""Build a non-geometric field-inspection target register from the qualitative underbody report.

Only component IDs, source/provenance labels, OEM part candidates, and tracked photo
references are carried forward. No proxy coordinates, shapes, dimensions, or radii
are copied into the field register.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "cad/reports/robot/underbody_component_collision_report_v1_1.json"
OUTPUT = ROOT / "cad/reports/vehicle/elantra_se_2025_underbody_inspection_target_register_v1.json"
PHOTO_ROOT = "assets/references/underbody_photos"
PHOTO_CATALOG_PATH = ROOT / PHOTO_ROOT / "reference_catalog.json"
PHOTO_RIGHTS_AUDIT = "docs/project/repository/THIRD_PARTY_ASSET_RIGHTS_AUDIT_2026-12-12.md"
PHOTO_RIGHTS_POLICY = {
    "rights_status": "THIRD_PARTY_RIGHTS_NOT_CLEARED",
    "license_status": "NO_GENERAL_REDISTRIBUTION_PERMISSION_RECORDED",
    "public_redistribution": "NOT_CLEARED",
    "rights_audit_ref": PHOTO_RIGHTS_AUDIT,
    "note": (
        "The project documentation license does not license these third-party photographs. "
        "The source/rights audit records no general permission to redistribute originals or derivatives."
    ),
}

SOURCE_REFERENCE_CATALOG = {
    "engine_room_under_cover_service_reference": {
        "resolution_status": "REFERENCE_LOCATED_APPLICABILITY_UNRESOLVED",
        "source_type": "third_party_service_manual_mirror",
        "url": "https://www.helantra7.com/hyundai_elantra_cn7_engine_room_under_cover-3284.html",
        "supports": (
            "The CN7 2021-2026 service-manual mirror contains an Engine Room Under Cover "
            "chapter and a removal/installation procedure naming the front under-cover component."
        ),
        "limitations": (
            "Third-party mirror, not an authenticated Hyundai TechInfo copy. It establishes the "
            "component family and service chapter only; it does not supply installed coordinates, "
            "panel contours, dimensions, or exact-build fitment evidence."
        ),
        "exact_build_fitment_confirmed": False,
        "geometry_authority": "NONE",
        "vehicle_scope": "Hyundai Elantra CN7 service-family mirror, model years 2021-2026; not VIN-specific.",
    },
    "exact_se_parts_catalog": {
        "resolution_status": "REFERENCE_LOCATED_APPLICABILITY_UNRESOLVED",
        "source_type": "secondary_hyundai_parts_catalog",
        "url": (
            "https://www.hyundaioempartsdirect.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/"
            "body--floor?assembly=5"
        ),
        "supports": (
            "The page is filtered to 2025 Hyundai Elantra SE 2.0L L4 Gas and lists left/right "
            "under-cover candidates 84217-AA000 and 84227-AA000."
        ),
        "limitations": (
            "The same catalog explicitly qualifies both candidates as Korea built, without N. "
            "The candidate vehicle's assembly plant and exact VIN/build are not confirmed, so "
            "these references remain conditional and must not be promoted to installed part identity. "
            "The catalog provides no installed geometry or dimensions."
        ),
        "exact_build_fitment_confirmed": False,
        "geometry_authority": "NONE",
        "vehicle_scope": "2025 Elantra SE 2.0L L4 Gas filtered catalog entry; Korea-built restriction remains.",
        "candidate_part_numbers": ["84217-AA000", "84227-AA000"],
    },
    "rear_torsion_beam_service_reference": {
        "resolution_status": "REFERENCE_LOCATED_APPLICABILITY_UNRESOLVED",
        "source_type": "third_party_service_manual_mirror_with_secondary_parts_cross_reference",
        "url": "https://www.helantra7.com/hyundai_elantra_cn7_rear_torsion_beam_axle-3487.html",
        "supports": (
            "The CN7 2021-2026 rear torsion beam axle chapter identifies the torsion beam axle "
            "and chassis bracket and describes service removal/replacement context. A separate "
            "parts-catalog candidate cross-reference is 55101-AAHY0."
        ),
        "limitations": (
            "The service-manual mirror is not an authenticated Hyundai TechInfo copy and does "
            "not provide installed coordinates, section dimensions, envelope or structural capacity. "
            "The 55101-AAHY0 parts-catalog candidate is listed for Elantra torsion-axle applications "
            "from 2023-08-07 / 2024-2026, without multi-link rear suspension; exact VIN/build "
            "applicability still requires confirmation."
        ),
        "exact_build_fitment_confirmed": False,
        "geometry_authority": "NONE",
        "vehicle_scope": "CN7 2021-2026 service-family mirror; separate 55101-AAHY0 candidate has conditional torsion-axle application.",
        "part_catalog_url": "https://www.hyundaipartsdeal.com/genuine/hyundai-torsion-axle-complete~55101-aahy0.html",
        "candidate_part_numbers": ["55101-AAHY0"],
    },
}


# Manufacturer trim specification and a filtered dealer-catalog route are kept
# separate from service identity sources: they establish variant architecture,
# not inspected geometry or VIN-specific installed-part identity.
VEHICLE_CONFIGURATION_REFERENCE_CATALOG = {
    "rear_torsion_beam": [
        {
            "reference_id": "hyundai_usa_2025_elantra_se_trim_specification",
            "source_type": "official_manufacturer_trim_specification",
            "source_url": "https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/se",
            "vehicle_scope": "2025 US-market Hyundai Elantra; SE is the first trim column in the manufacturer comparison table.",
            "supports": (
                "The manufacturer comparison identifies the SE trim as the first column and lists "
                "a coupled torsion beam axle as standard; multi-link rear suspension is not available "
                "for the first four trims and is standard only for N Line. The same SE column specifies "
                "a 2.0 L inline-four engine, multi-point fuel injection (MPI), and IVT."
            ),
            "trim_column_order": [
                "SE", "SEL Sport", "SEL Convenience", "Limited", "N Line"
            ],
            "se_configuration": {
                "engine_displacement_l": 2.0,
                "engine_type": "INLINE_4",
                "fuel_system": "MPI",
                "transmission": "IVT",
                "rear_suspension": "COUPLED_TORSION_BEAM_AXLE",
                "multi_link_rear_suspension": "NOT_AVAILABLE",
            },
            "limitations": (
                "Manufacturer trim specification confirms the published SE configuration only. "
                "It does not identify the VIN/build/plant of a particular candidate vehicle, prove "
                "the installed part number, or provide installed coordinates, geometry, dimensions, "
                "material, structural capacity, clearance, or suspension travel."
            ),
            "exact_vin_build_fitment_confirmed": False,
            "geometry_authority": "NONE",
        },
        {
            "reference_id": "2025_se_filtered_catalog_torsion_axle_candidate",
            "source_type": "secondary_dealer_parts_catalog",
            "source_url": (
                "https://hyundai.oempartsonline.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/"
                "suspension--suspension-springs-and-related-components"
            ),
            "corroborating_catalog_url": (
                "https://www.oemhyundaiparts.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/"
                "suspension--suspension-springs-and-related-components?assembly=5"
            ),
            "vehicle_scope": "Filtered catalog route: 2025 Hyundai Elantra SE 2.0L L4 Gas.",
            "supports": (
                "The filtered route lists 55101-AAHY0 as Axle Beam and describes it as "
                "Elantra torsion axle, from 08/07/2023. This candidate is consistent with "
                "the manufacturer-published SE torsion-beam architecture."
            ),
            "part_number": "55101-AAHY0",
            "catalog_name": "Axle Beam",
            "limitations": (
                "Secondary dealer catalog, not an authenticated VIN-specific Hyundai EPC extract. "
                "The filtered route is not proof that this exact part is installed on a particular "
                "vehicle; VIN/build/plant applicability and supersession still require confirmation. "
                "The catalog supplies no installed geometry or dimensions."
            ),
            "exact_vin_build_fitment_confirmed": False,
            "geometry_authority": "NONE",
        },
    ],
    "front_stabilizer_bar": [
        {
            "reference_id": "hyundai_usa_2025_elantra_se_front_suspension_specification",
            "source_type": "official_manufacturer_trim_specification",
            "source_url": "https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/se",
            "vehicle_scope": "2025 US-market Hyundai Elantra; SE is the first trim column in the manufacturer comparison table.",
            "supports": (
                "Hyundai lists MacPherson strut front suspension with coil springs and a front "
                "stabilizer bar as standard across all five published trims, including SE."
            ),
            "trim_column_order": ["SE", "SEL Sport", "SEL Convenience", "Limited", "N Line"],
            "se_configuration": {
                "front_suspension": "MACPHERSON_STRUT_WITH_COIL_SPRINGS",
                "front_stabilizer_bar": "STANDARD",
            },
            "limitations": (
                "Manufacturer trim specification confirms the published SE architecture only. "
                "It does not identify the VIN/build/plant of a particular candidate vehicle, prove "
                "the installed part number, or provide installed coordinates, geometry, dimensions, "
                "material, structural capacity, clearance, or suspension travel."
            ),
            "exact_vin_build_fitment_confirmed": False,
            "geometry_authority": "NONE",
        },
        {
            "reference_id": "2025_se_filtered_catalog_front_stabilizer_candidate",
            "source_type": "secondary_dealer_parts_catalog",
            "source_url": (
                "https://hyundai.oempartsonline.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/"
                "suspension--front-suspension"
            ),
            "corroborating_catalog_url": "https://hyundai.worldoemparts.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/suspension--front-suspension",
            "vehicle_scope": "Filtered catalog route: 2025 Hyundai Elantra SE 2.0L L4 Gas.",
            "supports": (
                "The filtered front-suspension catalog lists 54810-AA000 as Bar Assy-FR Stabilizer "
                "for the front position and describes the 2.0L application without multi-link rear suspension."
            ),
            "part_number": "54810-AA000",
            "catalog_name": "Bar Assy-FR Stabilizer",
            "limitations": (
                "Secondary dealer catalog, not an authenticated VIN-specific Hyundai EPC extract. "
                "The filtered route is not proof that this exact part is installed on a particular "
                "vehicle; VIN/build/plant applicability and supersession still require confirmation. "
                "The catalog supplies no installed geometry or dimensions."
            ),
            "exact_vin_build_fitment_confirmed": False,
            "geometry_authority": "NONE",
        },
    ],
}


# Secondary dealer-catalog references discovered after the first register audit.
# These are traceable candidates, not VIN-confirmed installed parts or geometry.
PART_REFERENCE_CATALOG = {
    "front_steering_rack": [
        {
            "part_number": "56531-AA000",
            "catalog_name": "Rack And Pinion Rack Gear",
            "fitment_statement": (
                "Catalog row: Elantra 2.0L, without N / without N-Line; shown on the "
                "2025 Elantra SE 2.0L L4 Gas-filtered steering catalog route."
            ),
            "candidate_provenance": "SECONDARY_DEALER_PARTS_CATALOG",
            "candidate_status": "VARIANT_CANDIDATE_NOT_VIN_VERIFIED",
            "source_url": (
                "https://hyundai.oempartsonline.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/"
                "steering--steering-gear-and-linkage"
            ),
            "exact_build_fitment_confirmed": False,
            "geometry_authority": "NONE",
            "limitations": (
                "The catalog labels this rack gear as included with the steering gear assembly "
                "and lists the 2.0L/non-N application. Its page still prompts the buyer to confirm "
                "fitment by vehicle/VIN. It is a secondary catalog record, not a VIN-specific "
                "Hyundai EPC extract or a dimensioned drawing."
            ),
        },
        {
            "part_number": "56500-AA000",
            "catalog_name": "Gear Assembly-Steering (Rack Assembly)",
            "fitment_statement": (
                "Catalog row: 2025 Elantra 2.0L MPI, without N / without N-Line; complete assembly."
            ),
            "candidate_provenance": "SECONDARY_DEALER_PARTS_CATALOG",
            "candidate_status": "ASSEMBLY_CROSS_REFERENCE_NOT_VIN_VERIFIED",
            "source_url": "https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/chassis/power_steering_gear_box.html",
            "exact_build_fitment_confirmed": False,
            "geometry_authority": "NONE",
            "limitations": (
                "The catalog distinguishes the DOHC-MPI assembly from the TCI/GDI candidate. "
                "This assembly reference supports the rack-gear candidate relationship only; "
                "it does not confirm the exact installed VIN/build or provide geometry."
            ),
        },
    ],
    "front_stabilizer_bar": [
        {
            "part_number": "54810-AA000",
            "catalog_name": "Bar Assy-FR Stabilizer",
            "fitment_statement": (
                "Catalog row: 2025 Elantra SE 2.0L L4 Gas route; front position; without "
                "multi-link rear suspension; 2.0L."
            ),
            "candidate_provenance": "SECONDARY_DEALER_PARTS_CATALOG",
            "candidate_status": "VARIANT_CANDIDATE_NOT_VIN_VERIFIED",
            "source_url": (
                "https://hyundai.oempartsonline.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/"
                "suspension--front-suspension"
            ),
            "exact_build_fitment_confirmed": False,
            "geometry_authority": "NONE",
            "limitations": (
                "The listing states that brackets and bushings are included and differentiates "
                "the 2.0L/no-multi-link candidate from the 1.6L/multi-link candidate. Fitment "
                "still requires vehicle/VIN confirmation; the catalog is not an authenticated "
                "VIN-specific Hyundai EPC extract and supplies no installed geometry."
            ),
        },
    ],
}

RELATED_PART_REFERENCE_CATALOG = {
    "front_engine_sump_guard": [
        {
            "part_number": "29110-AA000",
            "catalog_name": "Radiator Support Splash Shield / Under Cover",
            "reference_status": "RELATED_CATALOG_REFERENCE_NOT_EQUIVALENT_IDENTITY_UNCONFIRMED",
            "fitment_statement": (
                "2025 Elantra catalog row: front under cover; without N; Korea built."
            ),
            "source_url": (
                "https://www.hyundaioempartsdirect.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/"
                "body--radiator-support?assembly=1"
            ),
            "exact_build_fitment_confirmed": False,
            "geometry_authority": "NONE",
            "limitations": (
                "This is cataloged as a front radiator-support splash shield/under cover, not "
                "identified as an oil-sump guard. The Korea-built restriction and unconfirmed "
                "vehicle assembly plant prevent an exact-build match. Keep it as a related lead, "
                "not an OEM part candidate for the hypothesized sump-guard target."
            ),
            "catalog_cross_checks": [
                {
                    "source_name": "HyundaiPartsDeal 2025 Elantra Gas / Engine / Under Cover",
                    "source_type": "SECONDARY_DEALER_PARTS_CATALOG",
                    "source_url": "https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/under_cover.html",
                    "part_number": "29110-AA000",
                    "catalog_name": "Panel Assy-Under Cover",
                    "fitment_statement": (
                        "Fit note VEHICLE PACKAGE - SPORTS; fitting vehicle options 2.0L - NU PE / DOHC - MPI."
                    ),
                    "limitations": (
                        "Generic 2025 Elantra Gas catalog page, not a VIN-specific EPC extract. The package note "
                        "and 2.0L engine option do not prove the exact US SE build, assembly plant, or installed part."
                    ),
                },
                {
                    "source_name": "OEM Parts Online 2025 Elantra SE 2.0L / Radiator Support",
                    "source_type": "SECONDARY_DEALER_PARTS_CATALOG",
                    "source_url": "https://hyundai.oempartsonline.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/body--radiator-support",
                    "part_number": "29110-AA000",
                    "catalog_name": "Radiator Support Splash Shield / Under Cover",
                    "fitment_statement": "Front position; without N; Korea built.",
                    "limitations": (
                        "The catalog itself prompts the user to confirm fitment by vehicle; Korea-built restriction "
                        "remains unresolved for the candidate vehicle."
                    ),
                },
            ],
            "distinguishing_part_reference": {
                "part_number": "21510-2J150",
                "catalog_name": "Oil Pan",
                "source_url": "https://www.hyundaioempart.com/v/2025/hyundai/elantra/engine--oil-pan",
                "fitment_statement": (
                    "2.0L application from 12/04/2024; includes oil level sensor, drain plug and drain plug gasket."
                ),
                "interpretation": (
                    "Separate oil-pan catalog item; this distinction does not establish whether an additional "
                    "sump guard exists or whether the front under-cover is installed on the candidate vehicle."
                ),
            },
        },
        {
            "part_number": "21591-2J000",
            "catalog_name": "Protector",
            "catalog_code": "21097",
            "reference_status": "RELATED_CATALOG_PROTECTOR_ROLE_UNRESOLVED",
            "fitment_statement": (
                "2025 Elantra Gas / Belt Cover & Oil Pan listing: 2.0L - NU PE / DOHC - MPI / CVT 2WD."
            ),
            "source_url": (
                "https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/"
                "engine/belt_cover_oil_pan.html"
            ),
            "part_detail_url": "https://www.hyundaipartsdeal.com/genuine/hyundai-protector~21591-2j000.html",
            "part_detail_fitment": "2021-2026 Hyundai Elantra, DOHC - MPI; vehicle selection required to confirm exact fit.",
            "catalog_group_context": "Belt Cover & Oil Pan; four diagrams are listed, including 2.0L - NU PE variants.",
            "exploded_diagram_reference": {
                "source_page_url": "https://www.hyundaipartsdeal.com/genuine/hyundai-protector~21591-2j000.html",
                "diagram_image_url": "https://www.hyundaipartsdeal.com/resources/encry/diagram/hpd/2025/large/2fead23d7ecef0add3f4f544ea193342/7f9f7cf685dd398dd450339bffa1d67d.png",
                "source_type": "SECONDARY_DEALER_CATALOG_EXPLODED_DIAGRAM",
                "callout_code": "21097",
                "corresponding_part_number": "21591-2J000",
                "depicted_context": (
                    "The callout 21097 is shown as a separate component in the same exploded-diagram panel "
                    "as the 21510 engine oil-pan assembly."
                ),
                "visual_review_status": "REVIEWED_AS_EXPLODED_DIAGRAM_ONLY",
                "detailed_visual_observations": {
                    "callout_21097_rendering": (
                        "The 21097 leader identifies a separate small component symbol drawn near the oil-pan "
                        "assembly within the exploded-diagram panel."
                    ),
                    "oil_pan_callout": "21510 labels the engine oil-pan assembly in the same diagram panel.",
                    "other_visible_hardware_callouts": ["1140EM", "1140FX"],
                    "hardware_relationship": (
                        "These bolt callouts are visible in the same oil-pan exploded view; no specific "
                        "fastener-to-Protector attachment relationship is asserted."
                    ),
                    "spatial_relationship_status": "SAME_EXPLODED_PANEL_ONLY_NO_INSTALLED_POSITION_INFERRED",
                    "protected_component_status": "UNRESOLVED",
                    "part_function_status": "UNRESOLVED",
                    "visual_source_is_installed_photograph": False,
                },
                "supports": (
                    "The catalog illustration visually associates a distinct Protector callout with the "
                    "Belt Cover & Oil Pan exploded assembly; it does not establish the installed position "
                    "or the exact component that the protector shields."
                ),
                "limitations": (
                    "Exploded parts diagram, not an installed-view photograph or dimensioned engineering drawing. "
                    "Callout placement is not an installation coordinate, scale, clearance, mounting-point, "
                    "material, thickness, or functional specification. The diagram is a secondary dealer-catalog "
                    "asset; repository copy and public redistribution are not cleared."
                ),
                "repository_copy_created": False,
                "public_redistribution": "NOT_CLEARED",
                "metric_use": False,
                "geometry_authority": "NONE",
            },
            "contrast_part_reference": {
                "part_number": "21591-2M800",
                "catalog_name": "Protector",
                "fitment_statement": "1.6L GAMMA II / DOHC - TCI/GDI / DCT 7-speed 2WD in the same 2025 catalog family.",
            },
            "candidate_target_relation": (
                "Potentially relevant to front_engine_sump_guard, but the catalog's generic Protector label "
                "does not identify the protected component or establish that it is an oil-pan guard."
            ),
            "exact_build_fitment_confirmed": False,
            "geometry_authority": "NONE",
            "limitations": (
                "Secondary dealer-catalog evidence only. The part appears in the Belt Cover & Oil Pan group "
                "and is filtered to the 2.0L NU PE / DOHC-MPI / CVT 2WD option; the part detail page lists "
                "2021-2026 Elantra DOHC-MPI but requests vehicle selection to confirm fit. No explicit location, "
                "protected component, dimensions, mounting points, material, installed status, or exact VIN/build "
                "applicability is supplied. Keep as a related lead, not a confirmed sump-guard identity."
            ),
        },
    ],
}


EXTERNAL_VISUAL_REFERENCE_RIGHTS = {
    "rights_status": "THIRD_PARTY_RIGHTS_NOT_CLEARED",
    "repository_copy_created": False,
    "public_redistribution": "NOT_CLEARED",
    "metric_use": False,
    "geometry_authority": "NONE",
}

EXTERNAL_VISUAL_REFERENCE_CATALOG = {
    "center_exhaust_pipe_rear": [
        {
            "reference_id": "copart_2025_elantra_se_undercarriage_listing",
            "media_type": "auction_undercarriage_photo_listing",
            "source_url": "https://www.copart.com/lot/70725496/Photos/clean-title-2025-hyundai-elantra-se-fl-miami-south",
            "direct_media_url": None,
            "vehicle_scope": "2025 Hyundai Elantra SE, US auction listing; lot-level vehicle identity only.",
            "source_media_note": "Listing reports 36 photos, including one item categorized Undercarriage.",
            "supports": "A potentially relevant underside photograph exists for the exact model year and SE trim listing.",
            "target_visibility_status": "NOT_VISUALLY_VERIFIED_FOR_THIS_COMPONENT",
            "visual_review_status": "LISTING_METADATA_ONLY",
            "limitations": (
                "The image page was not accessible for visual inspection in this research pass. "
                "Its single Undercarriage item may not show the rear pipe segment or this target. "
                "No VIN/build details are adopted from the listing, and no photo is downloaded."
            ),
            "rights": {
                **EXTERNAL_VISUAL_REFERENCE_RIGHTS,
                "rights_audit_ref": "docs/project/repository/THIRD_PARTY_ASSET_RIGHTS_AUDIT_2026-12-12.md",
                "note": "Copart content is protected; the existing rights audit records no permission for reuse or redistribution. Keep as a link only unless an applicable written license is obtained.",
            },
        },
        {
            "reference_id": "hyundaipartsdeal_2025_elantra_exhaust_exploded_diagram",
            "media_type": "exploded_parts_diagram",
            "source_url": "https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/muffler_exhaust_pipe.html",
            "direct_media_url": "https://www.hyundaipartsdeal.com/resources/encry/diagram/hpd/2025/medium/e8e83136f2fb2112b0a2d0e60646a153/4f37f6dca68f56609a851130de50e17e.png",
            "vehicle_scope": "2025 Hyundai Elantra Gas parts catalog; separate 2.0L NU PE diagram, with emissions/tail-trim variants in the listing.",
            "source_media_note": "Exploded system diagram with front pipe, center assembly, rear muffler, hangers and heat protectors.",
            "supports": "Qualitative separation and naming of exhaust-system assemblies, including the center assembly and rear muffler.",
            "target_visibility_status": "ASSEMBLY_TOPOLOGY_ONLY",
            "visual_review_status": "REVIEWED_AS_EXPLODED_DIAGRAM",
            "limitations": (
                "This is an exploded parts illustration, not an as-installed photograph or a dimensioned drawing. "
                "It does not establish pipe routing, local height, clearances, support locations or exact-build fitment. "
                "Part rows vary by emissions regulation and tail-trim option."
            ),
            "rights": {
                **EXTERNAL_VISUAL_REFERENCE_RIGHTS,
                "note": "Third-party parts-catalog illustration; no redistribution permission is recorded. Retain citation/link only.",
            },
        },
    ],
    "rear_muffler": [
        {
            "reference_id": "copart_2025_elantra_se_undercarriage_listing",
            "media_type": "auction_undercarriage_photo_listing",
            "source_url": "https://www.copart.com/lot/70725496/Photos/clean-title-2025-hyundai-elantra-se-fl-miami-south",
            "direct_media_url": None,
            "vehicle_scope": "2025 Hyundai Elantra SE, US auction listing; lot-level vehicle identity only.",
            "source_media_note": "Listing reports 36 photos, including one item categorized Undercarriage.",
            "supports": "A potentially relevant underside photograph exists for the exact model year and SE trim listing.",
            "target_visibility_status": "NOT_VISUALLY_VERIFIED_FOR_THIS_COMPONENT",
            "visual_review_status": "LISTING_METADATA_ONLY",
            "limitations": (
                "The image page was not accessible for visual inspection in this research pass. "
                "The single Undercarriage item may not show the rear muffler. No VIN/build details are adopted, "
                "and no photo is downloaded."
            ),
            "rights": {
                **EXTERNAL_VISUAL_REFERENCE_RIGHTS,
                "rights_audit_ref": "docs/project/repository/THIRD_PARTY_ASSET_RIGHTS_AUDIT_2026-12-12.md",
                "note": "Copart content is protected; the existing rights audit records no permission for reuse or redistribution. Keep as a link only unless an applicable written license is obtained.",
            },
        },
        {
            "reference_id": "hyundaipartsdeal_2025_elantra_exhaust_exploded_diagram",
            "media_type": "exploded_parts_diagram",
            "source_url": "https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/muffler_exhaust_pipe.html",
            "direct_media_url": "https://www.hyundaipartsdeal.com/resources/encry/diagram/hpd/2025/medium/e8e83136f2fb2112b0a2d0e60646a153/4f37f6dca68f56609a851130de50e17e.png",
            "vehicle_scope": "2025 Hyundai Elantra Gas parts catalog; 2.0L NU PE DOHC-MPI row lists rear muffler 28710-AA600, with single-twin-tip note.",
            "source_media_note": "Exploded system diagram shows the rear muffler canister and system relationships.",
            "supports": "Qualitative part-family identification for the rear muffler assembly.",
            "target_visibility_status": "ASSEMBLY_TOPOLOGY_ONLY",
            "visual_review_status": "REVIEWED_AS_EXPLODED_DIAGRAM",
            "limitations": (
                "Not an installed photograph, dimensional drawing or VIN-specific EPC. The 2.0L DOHC-MPI "
                "catalog row and tail-trim/emissions qualifiers remain conditional; 28710-AA600 is not "
                "promoted beyond the source report's plant_restriction_unresolved status."
            ),
            "rights": {
                **EXTERNAL_VISUAL_REFERENCE_RIGHTS,
                "note": "Third-party parts-catalog illustration; no redistribution permission is recorded. Retain citation/link only.",
            },
        },
    ],
    "rear_torsion_beam": [
        {
            "reference_id": "copart_2025_elantra_se_undercarriage_listing",
            "media_type": "auction_undercarriage_photo_listing",
            "source_url": "https://www.copart.com/lot/70725496/Photos/clean-title-2025-hyundai-elantra-se-fl-miami-south",
            "direct_media_url": None,
            "vehicle_scope": "2025 Hyundai Elantra SE, US auction listing; lot-level vehicle identity only.",
            "source_media_note": "Listing reports 36 photos, including one item categorized Undercarriage.",
            "supports": "Potential source for an in-situ underside photograph of the 2025 SE; target coverage is unknown.",
            "target_visibility_status": "NOT_VISUALLY_VERIFIED_FOR_THIS_COMPONENT",
            "visual_review_status": "LISTING_METADATA_ONLY",
            "limitations": (
                "The image page was not accessible for visual inspection in this research pass. "
                "The single Undercarriage item may not show the rear axle beam. No VIN/build details are adopted, "
                "and no photo is downloaded."
            ),
            "rights": {
                **EXTERNAL_VISUAL_REFERENCE_RIGHTS,
                "rights_audit_ref": "docs/project/repository/THIRD_PARTY_ASSET_RIGHTS_AUDIT_2026-12-12.md",
                "note": "Copart content is protected; the existing rights audit records no permission for reuse or redistribution. Keep as a link only unless an applicable written license is obtained.",
            },
        },
        {
            "reference_id": "cn7_rear_torsion_beam_service_location_illustration",
            "media_type": "service_location_illustration",
            "source_url": "https://www.helantra7.com/hyundai_elantra_cn7_components_and_components_location-3484.html",
            "direct_media_url": "https://www.helantra7.com/images/components_and_components_location-3484/3259/scnss10303d.webp",
            "vehicle_scope": "Hyundai Elantra CN7 2021-2026 service-manual mirror; generic CN7 family reference.",
            "source_media_note": "Service illustration labels rear torsion beam axle (1) and rear torsion beam chassis bracket (2).",
            "supports": "Qualitative component naming and rear-axle topology only.",
            "target_visibility_status": "TOPOLOGY_ONLY_NOT_AS_INSTALLED_PHOTO",
            "visual_review_status": "REVIEWED_AS_SERVICE_ILLUSTRATION",
            "limitations": (
                "Third-party service-manual mirror, not an authenticated VIN-specific Hyundai TechInfo extract. "
                "The illustration is not dimensioned and does not establish installed coordinates, section, "
                "clearance, material, capacity or exact-build applicability."
            ),
            "rights": {
                **EXTERNAL_VISUAL_REFERENCE_RIGHTS,
                "note": "Third-party service-manual illustration; no redistribution permission is recorded. Retain citation/link only.",
            },
        },
        {
            "reference_id": "ebay_2023_2026_elantra_removed_rear_axle_beam_gallery",
            "media_type": "removed_component_photograph_listing",
            "source_url": "https://www.ebay.com/itm/136945029898",
            "direct_media_url": None,
            "vehicle_scope": "Seller listing describes a 2023-2026 Hyundai Elantra rear axle beam assembly; seller description says removed from a 2024 Elantra.",
            "source_media_note": "Search listing presents multiple photographs of the removed axle-beam assembly on a workshop floor.",
            "supports": "Qualitative component-family appearance only; removed component, not installed underbody evidence.",
            "target_visibility_status": "REMOVED_COMPONENT_NOT_INSTALLED",
            "visual_review_status": "GALLERY_METADATA_ONLY",
            "limitations": (
                "Not an in-situ vehicle photograph. Exact donor trim/VIN, component fitment, authenticity and "
                "image rights have not been independently verified. Do not use for installed geometry or dimensions."
            ),
            "rights": {
                **EXTERNAL_VISUAL_REFERENCE_RIGHTS,
                "note": "Seller/listing photographs; no redistribution permission is recorded. Retain listing link only.",
            },
        },
    ],
}


EXHAUST_VARIANT_CATALOG_EVIDENCE = {
    "center_exhaust_pipe_rear": [
        {
            "evidence_id": "hyundaipartsdeal_2025_28650_aa600_2l_nu_pe",
            "source_type": "secondary_dealer_parts_catalog",
            "source_url": "https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/muffler_exhaust_pipe.html",
            "diagram_family": "2025 Elantra Gas / 2.0L - NU PE",
            "part_number": "28650-AA600",
            "catalog_description": "Muffler Assy-Center",
            "catalog_fit_notes": [
                "LEV-3 SULEV 30",
                "muffler tail trim - single twin tip",
                "fitting vehicle options: 2.0L - NU PE / DOHC - MPI",
            ],
            "corroborating_catalog_entry": {
                "source_url": "https://hyundai.oempartsonline.com/v/2025/hyundai/elantra/exhaust--exhaust-components",
                "description": "Muffler & Pipe Assembly / Muffler; 2.0L without turbo; Elantra; without rear catalytic converter.",
            },
            "applicability_status": "SECONDARY_CATALOG_VARIANT_EVIDENCE_NOT_VIN_VERIFIED",
            "geometry_authority": "NONE",
            "limitations": (
                "Catalog evidence narrows one 2.0L DOHC-MPI branch but does not verify the target VIN, "
                "emissions certification label, installed rear-catalyst configuration or exact assembly. "
                "The second catalog describes the same part number as a 2.0L assembly without rear catalytic "
                "converter. No route, dimensions, position or local clearance is supplied."
            ),
        },
        {
            "evidence_id": "hyundaipartsdeal_2025_28600_aa600_2l_nu_pe",
            "source_type": "secondary_dealer_parts_catalog",
            "source_url": "https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/muffler_exhaust_pipe.html",
            "diagram_family": "2025 Elantra Gas / 2.0L - NU PE",
            "part_number": "28600-AA600",
            "catalog_description": "Muffler Complete-Center",
            "catalog_fit_notes": [
                "LEV-3 SULEV 30",
                "muffler tail trim - single twin tip",
                "fitting vehicle options: 2.0L - NU PE / DOHC - MPI",
            ],
            "corroborating_catalog_entry": {
                "source_url": "https://hyundai.oempartsonline.com/v/2025/hyundai/elantra/exhaust--exhaust-components",
                "description": "Muffler & Pipe Assembly / Center Muffler; 2.0L without turbo; Elantra; with rear catalytic converter.",
            },
            "applicability_status": "SECONDARY_CATALOG_VARIANT_EVIDENCE_NOT_VIN_VERIFIED",
            "geometry_authority": "NONE",
            "limitations": (
                "Catalog evidence lists the 2.0L DOHC-MPI branch but does not verify the target VIN, "
                "emissions certification label or installed rear-catalyst configuration. The second catalog "
                "describes the same part number as an assembly with rear catalytic converter. No route, "
                "dimensions, position or local clearance is supplied."
            ),
        },
    ],
    "rear_muffler": [
        {
            "evidence_id": "hyundaipartsdeal_2025_28710_aa600_2l_nu_pe",
            "source_type": "secondary_dealer_parts_catalog",
            "source_url": "https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/muffler_exhaust_pipe.html",
            "diagram_family": "2025 Elantra Gas / 2.0L - NU PE",
            "part_number": "28710-AA600",
            "catalog_description": "Muffler Assy-Rear",
            "catalog_fit_notes": [
                "muffler tail trim - single twin tip",
                "fitting vehicle options: 2.0L - NU PE / DOHC - MPI",
            ],
            "corroborating_catalog_entry": {
                "source_url": "https://hyundai.oempartsonline.com/v/2025/hyundai/elantra/exhaust--exhaust-components",
                "description": "Rear Muffler; Elantra; Korea built; 2.0L without turbo.",
            },
            "applicability_status": "VARIANT_CANDIDATE_PLANT_AND_VIN_UNRESOLVED",
            "geometry_authority": "NONE",
            "limitations": (
                "The 2.0L NU PE / DOHC-MPI and single-twin-tip listing is a more specific catalog cross-check, "
                "but the second catalog restricts the part to Korea-built Elantra. The actual assembly plant, "
                "VIN and installed tail-trim/emissions state remain unverified. No dimensions or installed "
                "geometry are supplied. Preserve the source report's plant_restriction_unresolved state."
            ),
        },
    ],
    "center_heat_shield": [
        {
            "evidence_id": "hyundaipartsdeal_2025_28793_aa000_center_heat_shield",
            "source_type": "secondary_dealer_parts_catalog",
            "source_url": "https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/muffler_exhaust_pipe.html",
            "part_number": "28793-AA000",
            "catalog_description": "Heat Shield",
            "catalog_fit_notes": ["2.0L without turbo, center", "position: center rear"],
            "applicability_status": "SUPPLEMENTAL_2L_NA_CATALOG_CROSS_CHECK_NOT_VIN_VERIFIED",
            "geometry_authority": "NONE",
            "limitations": "Parts-catalog naming/position only; not a dimensioned part drawing or as-installed geometry.",
        },
    ],
    "rear_heat_shield": [
        {
            "evidence_id": "hyundaipartsdeal_2025_28795_aa000_rear_heat_shield",
            "source_type": "secondary_dealer_parts_catalog",
            "source_url": "https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/muffler_exhaust_pipe.html",
            "part_number": "28795-AA000",
            "catalog_description": "Heat Shield",
            "catalog_fit_notes": ["2.0L without turbo, rear", "position: rear"],
            "applicability_status": "SUPPLEMENTAL_2L_NA_CATALOG_CROSS_CHECK_NOT_VIN_VERIFIED",
            "geometry_authority": "NONE",
            "limitations": "Parts-catalog naming/position only; not a dimensioned part drawing or as-installed geometry.",
        },
    ],
    "front_heat_shield": [
        {
            "evidence_id": "hyundaipartsdeal_2025_28525_2j300_front_heat_protector_variant_crosscheck",
            "source_type": "secondary_dealer_parts_catalog",
            "source_url": "https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/engine/exhaust_manifold.html",
            "diagram_family": "2025 Elantra Gas / Exhaust Manifold / 2.0L - NU PE",
            "part_number": "28525-2J300",
            "catalog_callout": "28525A",
            "catalog_description": "Protector-Heat",
            "catalog_fit_notes": [
                "Fitting vehicle options: 2.0L - NU PE / DOHC - MPI / CVT 2WD",
                "Fit note: ATKINSON engine package / LEV-3 SULEV 30 / Mexico-type emissions label",
            ],
            "part_detail_reference": {
                "source_url": "https://www.hyundaipartsdeal.com/genuine/hyundai-protector-heat~28525-2j300.html",
                "description": "Protector-Heat / other name Heat Shield; product page lists 2021-2026 Elantra DOHC-MPI but asks the buyer to select a vehicle to confirm fit.",
            },
            "contrasting_front_heat_shield_catalog_entry": {
                "source_url": "https://www.oemhyundaiparts.com/v/2025/hyundai/elantra/exhaust--exhaust-components",
                "part_number": "28788-BY000",
                "catalog_description": "Heat Shield",
                "catalog_position": "Front",
                "catalog_applications": [
                    "1.6L hybrid",
                    "1.6L turbo",
                    "2.0L with turbo",
                ],
                "interpretation": "This 2025 exhaust-components listing does not support 28788-BY000 for the 2.0L naturally aspirated SE configuration.",
            },
            "applicability_status": "CONDITIONAL_2L_MPI_MANIFOLD_CATALOG_REFERENCE_EMISSIONS_AND_VIN_UNRESOLVED",
            "geometry_authority": "NONE",
            "limitations": (
                "The 2025 2.0L NU PE manifold catalog links 28525-2J300 to the 2.0L DOHC-MPI/CVT 2WD option, "
                "but its fit note narrows the listing to an ATKINSON / LEV-3 SULEV 30 / Mexico-type emissions package. "
                "The product detail page is broader (2021-2026 Elantra DOHC-MPI) but still requires vehicle selection. "
                "This does not establish the emissions label or VIN applicability of the US SE candidate, and it does "
                "not prove that this manifold heat protector is identical to the separate front exhaust heat-shield "
                "target represented in the inspection model. The catalog does not provide installed geometry, "
                "dimensions, coordinates, material properties or attachment authority."
            ),
        },
    ],
}


KIND_QUESTIONS = {
    "subframe": [
        "Confirm physical presence and exact installed part/build identity.",
        "Capture the as-installed 3D envelope and actual section transitions; do not reuse proxy tube sections.",
        "Record visible attachment locations and nearby structures without treating them as approved robot interfaces.",
        "Record local lowest points and inaccessible/occluded regions with method and uncertainty.",
    ],
    "steering": [
        "Identify the physical steering assembly and installed variant.",
        "Capture the housing, rack, rods and connected envelope in safely controlled steering states.",
        "Record motion-dependent keep-outs only under an approved inspection procedure.",
    ],
    "suspension": [
        "Identify the physical links, arms, stabilizer and joints individually.",
        "Capture the installed geometry and state-dependent swept envelope using an approved safe suspension procedure.",
        "Record tire/wheel relationships and occlusions without assuming a static photo represents full travel.",
    ],
    "under_cover": [
        "Confirm exact panel identity, side, installed state and variant applicability.",
        "Capture the visible panel boundary, local lower surface, seams and visible attachment locations.",
        "Record hidden overlaps and areas masked by adjacent panels as not inspected.",
    ],
    "exhaust_pipe": [
        "Confirm exact exhaust/emissions variant and installed route.",
        "Capture the complete outer pipe envelope, joints, hangers and heat-shield relationships.",
        "Record thermal/service exclusion zones separately from mechanical support geometry.",
    ],
    "exhaust_canister": [
        "Confirm whether the canister is physically present and identify its exact variant/part.",
        "Capture the installed 3D envelope, connections, hangers and local lowest points.",
        "Record catalyst/emissions option uncertainty and service-removal access.",
    ],
    "heat_shield": [
        "Identify the exact shield and installed position.",
        "Capture its actual contour, stand-off, attachment locations and relationship to hot components.",
        "Do not treat a shield as a structural member or approved support surface.",
    ],
}


def git_tracked_paths(root: Path) -> set[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True
    )
    return {item.decode("utf-8") for item in result.stdout.split(b"\0") if item}


def load_photo_catalog(path: Path = PHOTO_CATALOG_PATH) -> dict[str, dict[str, Any]]:
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("underbody photo reference_catalog must be a list")
    catalog: dict[str, dict[str, Any]] = {}
    for item in data:
        if not isinstance(item, dict) or not isinstance(item.get("file"), str):
            continue
        if item["file"] in catalog:
            raise ValueError(f"duplicate photo catalog entry: {item['file']}")
        catalog[item["file"]] = item
    return catalog


def source_reference(key: str, source_evidence: dict[str, Any]) -> dict[str, Any]:
    evidence = source_evidence.get(key)
    if isinstance(evidence, dict):
        return {
            "source_key": key,
            "resolution_status": "SOURCE_RECORD_PRESENT",
            "source_type": "source_report_record",
            "url": evidence.get("url"),
            "image_url": evidence.get("image"),
            "supports": evidence.get("supports"),
            "limitations": evidence.get("limitation"),
            "exact_build_fitment_confirmed": False,
            "geometry_authority": "NONE",
        }
    fallback = SOURCE_REFERENCE_CATALOG.get(key)
    if fallback is not None:
        return {"source_key": key, **fallback}
    return {
        "source_key": key,
        "resolution_status": "UNRESOLVED_SOURCE_KEY_IN_SOURCE_REPORT",
        "source_type": "unresolved",
        "url": None,
        "supports": None,
        "limitations": "The source report references this key but no source record or traceable fallback has been located.",
        "exact_build_fitment_confirmed": False,
        "geometry_authority": "NONE",
    }


def build_register(
    report: dict[str, Any],
    tracked_paths: set[str],
    photo_catalog: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    source_evidence = report.get("source_evidence", {})
    if photo_catalog is None:
        photo_catalog = load_photo_catalog()
    models = report.get("component_models")
    if not isinstance(models, list) or not models:
        raise ValueError("source report component_models must be a non-empty list")

    targets: list[dict[str, Any]] = []
    for component in models:
        if not isinstance(component, dict) or not isinstance(component.get("id"), str):
            raise ValueError("each component model must have a stable string id")
        identity_keys = component.get("component_identity_evidence", [])
        if not isinstance(identity_keys, list):
            raise ValueError(f"{component['id']}: component_identity_evidence must be a list")
        photo_refs = component.get("photo_zone_reference", [])
        if not isinstance(photo_refs, list):
            raise ValueError(f"{component['id']}: photo_zone_reference must be a list")

        photos = []
        for filename in photo_refs:
            path = f"{PHOTO_ROOT}/{filename}"
            catalog_entry = photo_catalog.get(filename)
            photos.append({
                "repo_path": path,
                "repository_tracking": "TRACKED" if path in tracked_paths else "NOT_FOUND_IN_GIT_INDEX",
                "working_tree_materialization": (
                    "PRESENT" if (ROOT / path).is_file()
                    else "NOT_MATERIALIZED_OR_NOT_PRESENT_IN_WORKTREE"
                ),
                "catalog_status": "CATALOG_ENTRY_PRESENT" if catalog_entry else "NO_CATALOG_ENTRY",
                "vehicle_scope": catalog_entry.get("vehicle") if catalog_entry else None,
                "zone": catalog_entry.get("zone") if catalog_entry else None,
                "source_url": catalog_entry.get("source") if catalog_entry else None,
                "direct_image_url": catalog_entry.get("direct_image") if catalog_entry else None,
                "source_evidence_note": catalog_entry.get("evidence") if catalog_entry else None,
                "permitted_qualitative_use": catalog_entry.get("use") if catalog_entry else None,
                "metric_use": catalog_entry.get("metric_use") if catalog_entry else None,
                "rights": dict(PHOTO_RIGHTS_POLICY),
            })

        part_candidates = []
        for part in component.get("oem_parts", []):
            if not isinstance(part, dict):
                continue
            part_candidates.append({
                "part_number": part.get("number"),
                "catalog_name": part.get("name"),
                "fitment_statement": part.get("fitment"),
                "fitment_status_from_source_report": part.get("status"),
                "source_url": part.get("source"),
            })

        catalog_candidates = [dict(item) for item in PART_REFERENCE_CATALOG.get(component["id"], [])]
        related_catalog_references = [
            dict(item) for item in RELATED_PART_REFERENCE_CATALOG.get(component["id"], [])
        ]
        external_visual_references = [
            dict(item) for item in EXTERNAL_VISUAL_REFERENCE_CATALOG.get(component["id"], [])
        ]
        supplemental_catalog_evidence = [
            dict(item) for item in EXHAUST_VARIANT_CATALOG_EVIDENCE.get(component["id"], [])
        ]

        targets.append({
            "target_id": component["id"],
            "component_family": component.get("kind"),
            "assembly_group": component.get("oem_assembly"),
            "inspection_status": "NOT_INSPECTED",
            "geometry_authority": "NONE",
            "source_report_geometry_status": component.get("status"),
            "source_report_confidence_class": component.get("evidence_confidence_class"),
            "source_report_oem_geometry_note": component.get("oem_geometry_status"),
            "variant_fitment_status_from_source_report": component.get("oem_fitment_status"),
            "variant_fitment_label_from_source_report": component.get("oem_fitment_label"),
            "identity_source_references": [
                source_reference(key, source_evidence) for key in identity_keys
            ],
            "unresolved_identity_source_keys": [
                key for key in identity_keys
                if key not in source_evidence and key not in SOURCE_REFERENCE_CATALOG
            ],
            "scope_limited_identity_source_keys": [
                key for key in identity_keys
                if key in SOURCE_REFERENCE_CATALOG
            ],
            "vehicle_configuration_references": [
                dict(item)
                for item in VEHICLE_CONFIGURATION_REFERENCE_CATALOG.get(component["id"], [])
            ],
            "oem_part_candidates": part_candidates + catalog_candidates,
            "related_catalog_references": related_catalog_references,
            "external_visual_references": external_visual_references,
            "supplemental_catalog_evidence": supplemental_catalog_evidence,
            "photo_references": photos,
            "inspection_questions": KIND_QUESTIONS.get(component.get("kind"), [
                "Confirm physical presence and exact installed identity/variant.",
                "Capture the as-installed 3D envelope, datums, method, instrument and uncertainty.",
                "Record local obstructions, adjacent components and service access.",
                "Mark occluded/inaccessible areas as not inspected; do not interpolate proxy geometry.",
            ]),
            "capture_record_ref": None,
            "numeric_measurements": [],
            "notes": (
                "This is an inspection target, not a physical inventory or measured geometry. "
                "No source proxy coordinates, centerlines, radii, dimensions or shape parameters "
                "are carried into this register."
            ),
        })

    unresolved = sorted({
        key for target in targets for key in target["unresolved_identity_source_keys"]
    })
    scope_limited = sorted({
        key for target in targets for key in target["scope_limited_identity_source_keys"]
    })
    no_photo = [target["target_id"] for target in targets if not target["photo_references"]]
    photo_without_catalog = sorted({
        photo["repo_path"]
        for target in targets for photo in target["photo_references"]
        if photo["catalog_status"] != "CATALOG_ENTRY_PRESENT"
    })
    no_part = [target["target_id"] for target in targets if not target["oem_part_candidates"]]
    targets_with_external_visual_references = [
        target["target_id"] for target in targets if target["external_visual_references"]
    ]
    targets_with_supplemental_catalog_evidence = [
        target["target_id"] for target in targets if target["supplemental_catalog_evidence"]
    ]
    related_only = [
        target["target_id"] for target in targets
        if target["related_catalog_references"] and not target["oem_part_candidates"]
    ]

    return {
        "schema_id": "elantra_se_2025_underbody_inspection_target_register_v1",
        "schema_version": 1,
        "status": "INSPECTION_PLAN_ONLY_NOT_PHYSICAL_INVENTORY",
        "vehicle_candidate": report.get("vehicle"),
        "source_report": "cad/reports/robot/underbody_component_collision_report_v1_1.json",
        "source_report_status": report.get("status"),
        "source_report_assumption": report.get("assumptions"),
        "component_target_count": len(targets),
        "geometry_copied_from_source": False,
        "physical_observations_present": False,
        "clearance_authority": False,
        "vehicle_contact_or_support_authority": False,
        "loaded_lift_or_operation_authority": False,
        "photo_rights_policy": dict(PHOTO_RIGHTS_POLICY),
        "summary": {
            "unresolved_identity_source_key_count": len(unresolved),
            "unresolved_identity_source_keys": unresolved,
            "scope_limited_identity_source_key_count": len(scope_limited),
            "scope_limited_identity_source_keys": scope_limited,
            "targets_without_photo_reference": no_photo,
            "photo_refs_without_catalog_entry": photo_without_catalog,
            "targets_without_oem_part_candidate": no_part,
            "targets_with_related_catalog_reference_only": related_only,
            "targets_with_external_visual_references": targets_with_external_visual_references,
            "targets_with_supplemental_catalog_evidence": targets_with_supplemental_catalog_evidence,
            "photo_refs_not_materialized_due_to_sparse_checkout": sorted({
                photo["repo_path"]
                for target in targets for photo in target["photo_references"]
                if photo["repository_tracking"] == "TRACKED"
                and photo["working_tree_materialization"] != "PRESENT"
            }),
        },
        "interpretation": [
            "Component presence, exact variant and installed positions are not established by this register.",
            "Part-number candidates retain their provenance and fitment limits; secondary dealer-catalog candidates are not silently promoted to exact-build identity.",
            "Related catalog references are not counted as OEM part candidates when component equivalence is not established.",
            "External visual references are source links only; they do not count as repository photo references or physical inspection evidence.",
            "Supplemental catalog evidence refines variant descriptions only; it does not establish the VIN-installed part or any geometry.",
            "A located secondary source resolves a missing source key only at the document-reference level; applicability and geometry authority remain unresolved.",
            "Source report geometry is excluded. All 25 targets require physical/OEM evidence before any clearance claim.",
            "A missing photo in a sparse working tree is not evidence that the asset is absent from the repository.",
            "Photo references are qualitative only (metric_use=false) and are not cleared for public redistribution; see the linked third-party rights audit.",
        ],
        "targets": targets,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    try:
        report = json.loads(args.input.read_text(encoding="utf-8"))
        inventory = build_register(report, git_tracked_paths(ROOT))
    except (OSError, json.JSONDecodeError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(inventory, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "status": inventory["status"],
        "component_target_count": inventory["component_target_count"],
        "geometry_copied_from_source": inventory["geometry_copied_from_source"],
        **inventory["summary"],
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
