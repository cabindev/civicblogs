"""POST /api/v1/import/facebook/ — ให้ Hermes สั่งนำเข้าโพสต์ใหม่จากเพจ Facebook โดยไม่ต้องถือรหัสฐานข้อมูล

เรียกด้วย header  X-Import-Key: <IMPORT_API_KEY>
body (JSON, ไม่ใส่ก็ได้):  {"since": "3d", "status": "published", "dry_run": false, "max": null}

รันคำสั่ง import_facebook_posts ตัวเดิมบนเซิร์ฟเวอร์นี้ (กันซ้ำด้วย Post.source_id อยู่แล้ว รันซ้ำได้)
แล้วคืนข้อความที่คำสั่งพิมพ์ออกมา

ปิดอยู่จนกว่าจะตั้ง IMPORT_API_KEY ใน App Settings — ไม่มีคีย์ = ตอบ 404 เหมือนไม่มี endpoint นี้
ต้องตั้ง FACEBOOK_PAGE_ID / FACEBOOK_PAGE_TOKEN ด้วย (คำสั่งอ่านจาก env)
"""

import hmac
import io
import json
import os
import re

from django.core.management import call_command
from django.core.management.base import CommandError
from django.http import Http404, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

SINCE_RE = re.compile(r"^(\d{1,3}d|\d{4}-\d{2}-\d{2})$")
STATUSES = {"draft", "published", "archived"}


@csrf_exempt
@require_POST
def import_facebook(request):
    key = os.environ.get("IMPORT_API_KEY", "")
    if not key:
        raise Http404()
    if not hmac.compare_digest(request.headers.get("X-Import-Key", ""), key):
        return JsonResponse({"ok": False, "error": "forbidden"}, status=403)

    try:
        body = json.loads(request.body or b"{}")
    except ValueError:
        return JsonResponse({"ok": False, "error": "body must be JSON"}, status=400)

    since = str(body.get("since") or "3d")
    status = str(body.get("status") or "published")
    if not SINCE_RE.match(since) or status not in STATUSES:
        return JsonResponse({"ok": False, "error": "since must be like 3d or 2026-12-01; "
                                                   "status draft|published|archived"}, status=400)
    args = {"since": since, "status": status, "dry_run": bool(body.get("dry_run"))}
    if body.get("max"):
        args["max_posts"] = int(body["max"])

    out = io.StringIO()
    try:
        call_command("import_facebook_posts", stdout=out, stderr=out, no_color=True, **args)
    except CommandError as e:
        return JsonResponse({"ok": False, "error": str(e), "output": out.getvalue()[-4000:]}, status=502)
    return JsonResponse({"ok": True, "output": out.getvalue()[-8000:]})
