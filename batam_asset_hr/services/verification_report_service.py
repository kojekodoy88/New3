"""Self-contained local verification report for encrypted backup files."""

from html import escape


def build_verification_report(result: dict) -> str:
    rows = [
        ("Verification result", "Valid — authenticated encryption and archive checks passed"),
        ("Verified at", result["verified_at"]),
        ("Backup created at", result["created_at"]),
        ("Encrypted backup size", _size(result["archive_bytes"])),
        ("Database snapshot size", _size(result["database_bytes"])),
        ("Employee records", f"{result['employees']:,}"),
        ("User accounts", f"{result['users']:,}"),
        ("Audit records", f"{result['audit_records']:,}"),
        ("Employee photo files", f"{result['photo_files']:,}"),
        ("Backup fingerprint (SHA-256)", result["fingerprint"]),
    ]
    table_rows = "".join(f"<tr><th>{escape(label)}</th><td>{escape(value)}</td></tr>" for label, value in rows)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>BATAM HR Backup Verification</title>
<style>
@page {{ size: A4; margin: 16mm; }}
body {{ font-family: Arial, sans-serif; color: #14213D; margin: 0; line-height: 1.5; }}
.masthead {{ border-bottom: 4px solid #006FE6; padding-bottom: 15px; margin-bottom: 24px; }}
.kicker {{ color: #F78B1F; font-size: 10px; font-weight: 700; letter-spacing: 1.5px; }}
h1 {{ color: #003F80; font-size: 25px; margin: 5px 0; }}
.status {{ background: #EAF7EE; border-left: 4px solid #269A55; padding: 12px; font-weight: 700; margin: 18px 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 11px; }}
th, td {{ border-bottom: 1px solid #DCE8F4; padding: 9px; text-align: left; vertical-align: top; }}
th {{ width: 36%; color: #003F80; background: #F3F7FC; }} td {{ overflow-wrap: anywhere; }}
.footer {{ border-top: 1px solid #DCE8F4; color: #64748B; font-size: 9px; margin-top: 30px; padding-top: 8px; }}
@media print {{ .no-print {{ display: none; }} body {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }} }}
</style></head><body>
<button class="no-print" onclick="window.print()" style="margin:0 0 12px;background:#F78B1F;color:white;border:0;padding:9px 14px;font-weight:bold;cursor:pointer;">Print this report</button>
<header class="masthead"><div class="kicker">BATAM ASSET HR · LOCAL DATA PROTECTION</div><h1>Encrypted backup verification report</h1></header>
<div class="status">VALID — The selected backup was decrypted, authenticated, and validated without restoring or changing local HR data.</div>
<table>{table_rows}</table><footer class="footer">BATAM ASSET HR Intelligence System · Local confidential document</footer>
</body></html>"""


def _size(value: int) -> str:
    if value < 1024:
        return f"{value} bytes"
    if value < 1024 * 1024:
        return f"{value / 1024:.1f} KB"
    return f"{value / (1024 * 1024):.1f} MB"
