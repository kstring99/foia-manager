import os
from datetime import datetime, timedelta
from pathlib import Path

# Load env files: .env.local overrides .env (neither is committed)
_base = Path(__file__).parent.parent
for _env_name in (".env", ".env.local"):
    _env_path = _base / _env_name
    if _env_path.exists():
        with open(_env_path) as _f:
            for _line in _f:
                _line = _line.strip()
                if _line and not _line.startswith("#") and "=" in _line:
                    _k, _v = _line.split("=", 1)
                    if _env_name == ".env.local":
                        os.environ[_k.strip()] = _v.strip()
                    else:
                        os.environ.setdefault(_k.strip(), _v.strip())

from flask import Flask, request, jsonify, send_from_directory, abort

from app import foia

app = Flask(__name__, static_folder=str(_base / "static"))


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "foia.html")


@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory(app.static_folder, filename)


@app.route("/api/foia/jurisdictions")
def get_jurisdictions():
    reg = foia.load_registry()
    jurisdictions = list(reg.get("jurisdictions", {}).keys())
    return jsonify({"jurisdictions": jurisdictions})


@app.route("/api/foia/agencies/<jurisdiction>")
def get_agencies(jurisdiction):
    agencies = foia.get_agencies_for_jurisdiction(jurisdiction)
    if not agencies:
        return jsonify({"jurisdiction": jurisdiction, "agencies": [], "needed": list(foia.STANDARD_AGENCY_TYPES.keys())})
    return jsonify({"jurisdiction": jurisdiction, "agencies": agencies})


@app.route("/api/foia/agencies", methods=["POST"])
def add_agency():
    agency_id = foia.add_agency(
        jurisdiction=request.form["jurisdiction"],
        agency_type=request.form["agency_type"],
        name=request.form["name"],
        method=request.form["method"],
        contact_email=request.form.get("contact_email") or None,
        contact_phone=request.form.get("contact_phone") or None,
        form_url=request.form.get("form_url") or None,
        portal_url=request.form.get("portal_url") or None,
        mailing_address=request.form.get("mailing_address") or None,
        notes=request.form.get("notes") or None,
    )
    return jsonify({"agency_id": agency_id, "status": "registered"})


@app.route("/api/foia/generate", methods=["POST"])
def generate_requests():
    site_info = {
        "address": request.form["address"],
        "city": request.form["city"],
        "state": request.form["state"],
        "zip_code": request.form["zip_code"],
        "parcel_number": request.form.get("parcel_number", ""),
        "business_names": [b.strip() for b in request.form.get("business_names", "").split("\n") if b.strip()],
        "start_year": request.form.get("start_year", "2000"),
        "project_number": request.form.get("project_number", ""),
    }
    consultant_info = {
        "name": request.form.get("consultant_name", ""),
        "title": request.form.get("consultant_title", ""),
        "email": request.form.get("consultant_email", ""),
        "phone": request.form.get("consultant_phone", ""),
        "company": request.form.get("company_name", ""),
        "company_address": request.form.get("company_address", ""),
    }

    requests_list = foia.generate_all_requests(request.form["jurisdiction"], site_info, consultant_info)

    for req in requests_list:
        if req.get("request_id"):
            foia.track_request(req)

    return jsonify({"requests": requests_list, "count": len(requests_list)})


@app.route("/api/foia/requests/<request_id>/sent", methods=["POST"])
def mark_request_sent(request_id):
    foia.mark_sent(request_id)
    return jsonify({"status": "sent", "follow_up_due": (datetime.now() + timedelta(days=14)).isoformat()[:10]})


@app.route("/api/foia/requests/<request_id>/received", methods=["POST"])
def mark_request_received(request_id):
    summary = request.form.get("summary", "")
    foia.mark_received(request_id, summary)
    return jsonify({"status": "received"})


@app.route("/api/foia/requests/<request_id>/no-records", methods=["POST"])
def mark_no_records(request_id):
    foia.mark_no_records(request_id)
    return jsonify({"status": "no_records"})


@app.route("/api/foia/follow-ups")
def get_follow_ups():
    due = foia.get_follow_ups_due()
    return jsonify({"follow_ups": due, "count": len(due)})


@app.route("/api/foia/project/<project_number>")
def get_project_requests(project_number):
    requests_list = foia.get_requests_by_project(project_number)
    return jsonify({"requests": requests_list, "count": len(requests_list)})


@app.route("/api/foia/roc/<project_number>")
def get_roc(project_number):
    requests_list = foia.get_requests_by_project(project_number)
    if not requests_list:
        return (
            '<div style="text-align:center;padding:40px;color:#718096;">'
            '<p style="font-size:1.2em;margin-bottom:8px;">No requests found for this project.</p>'
            '<p>Generate requests first using the <strong>New Project Request</strong> section above, '
            'then come back here to export the ROC table.</p></div>',
            200,
            {"Content-Type": "text/html"},
        )
    html = foia.generate_roc_html(project_number)
    return html, 200, {"Content-Type": "text/html"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8001, debug=True)
