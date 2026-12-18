"""
BlueScan - Bluetooth Low Energy (BLE) defensive audit tool.
Only scan and inspect devices you own or are explicitly authorized to test.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from bleak import BleakClient, BleakScanner
except ImportError:
    print("Missing dependency. Install it with: python -m pip install -r requirements.txt")
    raise SystemExit(1)


def security_assessment(properties: list[str]) -> dict[str, Any]:
    """
    Conservative, passive assessment only.
    GATT properties do not prove whether authentication is required.
    Never attempt writes or pairing bypasses.
    """
    normalized = {str(item).lower() for item in properties}
    write_properties = sorted(normalized.intersection({"write", "write-without-response"}))

    if write_properties:
        verdict = "REVIEW_REQUIRED"
        explanation = (
            "This characteristic advertises a write capability. Its authentication "
            "requirements cannot be determined from the property list alone. Verify "
            "the security configuration on a device you own using its firmware or "
            "vendor documentation."
        )
    else:
        verdict = "NO_WRITE_PROPERTY_ADVERTISED"
        explanation = "No GATT write property was reported for this characteristic."

    return {
        "write_capable": bool(write_properties),
        "write_properties": write_properties,
        "verdict": verdict,
        "authentication_status": "UNKNOWN_NOT_PROBED",
        "explanation": explanation,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="BlueScan: discover BLE devices and perform a passive GATT review."
    )
    parser.add_argument(
        "--scan-duration", type=float, default=10.0,
        help="BLE scan duration in seconds (default: 10)."
    )
    parser.add_argument(
        "--output", type=Path, default=Path("reports/bluescan-report.json"),
        help="Path for the JSON report."
    )
    return parser.parse_args()


async def discover_devices(duration: float) -> list[dict[str, Any]]:
    print(f"\n[*] Scanning for BLE advertisements for {duration:g} seconds...")
    discovered = await BleakScanner.discover(timeout=duration, return_adv=True)

    devices: list[dict[str, Any]] = []
    for address, pair in discovered.items():
        device, advertisement = pair
        devices.append({
            "device": device,
            "name": device.name or advertisement.local_name or "Unknown",
            "address": address,
            "rssi": getattr(advertisement, "rssi", None),
            "advertised_services": list(advertisement.service_uuids or []),
        })

    devices.sort(key=lambda item: item["name"].lower())
    print(f"[+] Found {len(devices)} BLE device(s).")
    for index, item in enumerate(devices, start=1):
        rssi = item["rssi"] if item["rssi"] is not None else "N/A"
        print(f"  {index:>2}. {item['name']} | {item['address']} | RSSI: {rssi} dBm")

    return devices


async def inspect_selected_device(entry: dict[str, Any]) -> dict[str, Any]:
    device = entry["device"]
    result: dict[str, Any] = {
        "name": entry["name"],
        "address": entry["address"],
        "rssi_dbm": entry["rssi"],
        "advertised_services": entry["advertised_services"],
        "connection_status": "NOT_ATTEMPTED",
        "services": [],
        "error": None,
    }

    print(f"\n[*] Connecting to selected lab device: {entry['name']} ({entry['address']})")
    try:
        async with BleakClient(device, timeout=15.0) as client:
            result["connection_status"] = "CONNECTED"
            for service in client.services:
                service_item: dict[str, Any] = {
                    "uuid": service.uuid,
                    "description": service.description,
                    "characteristics": [],
                }
                for characteristic in service.characteristics:
                    properties = list(characteristic.properties or [])
                    service_item["characteristics"].append({
                        "uuid": characteristic.uuid,
                        "description": characteristic.description,
                        "properties": properties,
                        "security_assessment": security_assessment(properties),
                    })
                result["services"].append(service_item)

        print(f"[+] Inspected {len(result['services'])} service(s).")
    except Exception as exc:
        result["connection_status"] = "FAILED"
        result["error"] = f"{type(exc).__name__}: {exc}"
        print(f"[!] Could not inspect device: {result['error']}")

    return result


def save_report(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[+] Report saved to: {path.resolve()}")


async def run() -> int:
    args = parse_args()
    if not 2 <= args.scan_duration <= 300:
        print("[!] Scan duration must be between 2 and 300 seconds.")
        return 2

    print("=" * 58)
    print(" BlueScan | BLE Defensive Scanner")
    print(" Authorized devices and isolated lab use only")
    print("=" * 58)

    try:
        devices = await discover_devices(args.scan_duration)
    except Exception as exc:
        print(f"[!] BLE scan failed: {type(exc).__name__}: {exc}")
        print("[i] Check that Bluetooth is enabled and your adapter is available.")
        return 1

    report: dict[str, Any] = {
        "tool": "BlueScan",
        "version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scan_duration_seconds": args.scan_duration,
        "scope_notice": "Only devices owned by the operator or explicitly authorized for testing.",
        "devices_discovered": [
            {
                "name": item["name"],
                "address": item["address"],
                "rssi_dbm": item["rssi"],
                "advertised_services": item["advertised_services"],
            }
            for item in devices
        ],
        "device_inspection": None,
        "limitations": [
            "A GATT write property does not prove that unauthenticated writes are allowed.",
            "Authentication requirements are reported as unknown unless verified through authorized device configuration.",
            "BlueScan does not write to characteristics, bypass pairing, or test access controls by attempting unauthorized operations.",
            "Only inspect devices you own or have explicit permission to test.",
        ],
    }

    if devices:
        choice = input(
            "\nInspect one of YOUR authorized lab devices? [y/N]: "
        ).strip().lower()
        if choice == "y":
            raw_index = input("Enter the device number from the list: ").strip()
            try:
                index = int(raw_index) - 1
                if not 0 <= index < len(devices):
                    raise ValueError
            except ValueError:
                print("[!] Invalid selection. Skipping connection.")
            else:
                confirmation = input(
                    "Confirm you own this device or have explicit permission to test it [yes/no]: "
                ).strip().lower()
                if confirmation == "yes":
                    report["device_inspection"] = await inspect_selected_device(devices[index])
                else:
                    print("[i] Authorization not confirmed; no connection was made.")

    save_report(args.output, report)
    print("[+] BlueScan finished.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(asyncio.run(run()))
    except KeyboardInterrupt:
        print("\n[!] Scan interrupted by user.")
        raise SystemExit(130)
