from django.test import TestCase
from .models import *
class CoreTests(TestCase):
    def test_pages_search_and_permissions(self):
        d = Department.objects.create(name="ICU")
        e = Equipment.objects.create(asset_id="V-01", name="Ventilator", department=d)
        self.assertEqual(self.client.get("/").status_code, 200)
        self.client.force_login(User.objects.create_user("s", password="x"))
        self.assertContains(self.client.get("/equipment/?q=V-01"), "Ventilator")
        self.assertEqual(self.client.get("/dashboard/").status_code, 200)
        self.assertEqual(self.client.get("/equipment/new/").status_code, 403)
        self.assertEqual(self.client.delete(f"/api/equipment/{e.pk}/").status_code, 403)

class WorkflowTests(TestCase):
    def test_request_to_completion(self):
        d = Department.objects.create(name="ICU")
        e = Equipment.objects.create(asset_id="V-01", name="Ventilator", department=d)
        staff, eng, boss = (User.objects.create_user(n, role=n) for n in ("staff","engineer","admin"))
        self.client.force_login(staff)
        self.client.post("/requests/new/", {"equipment":e.pk,"priority":"high","problem":"Alarm"})
        url = f"/requests/{MaintenanceRequest.objects.get().pk}/"
        self.assertEqual(self.client.post(url, {"engineer":eng.pk}).status_code, 403)
        self.client.force_login(boss); self.client.post(url, {"engineer":eng.pk})
        self.client.force_login(eng)
        self.client.post(url, {"status":"completed","observation":"Fixed"})
        self.assertEqual(MaintenanceRequest.objects.get().status, "completed")
        self.assertContains(self.client.get(url), "Fixed")
        for p in ("/dashboard/", "/requests/", "/"): self.assertEqual(self.client.get(p).status_code, 200)

class PortalTests(TestCase):
    def test_each_portal_accepts_only_its_role(self):
        roles = ("admin","engineer","staff")
        for r in roles: User.objects.create_user(r, password="Str0ng-pass!", role=r)
        User.objects.create_superuser("root", password="Str0ng-pass!")
        for portal in roles:
            for name in (*roles, "root"):
                self.client.logout()
                res = self.client.post(f"/login/{portal}/", {"username":name,"password":"Str0ng-pass!"})
                allowed = portal == ("admin" if name == "root" else name)
                self.assertEqual(res.status_code, 302 if allowed else 200, (portal, name))
                self.assertEqual("_auth_user_id" in self.client.session, allowed)
                if allowed:
                    self.assertEqual(self.client.get("/dashboard/").status_code, 200)
                    self.assertEqual(self.client.get("/equipment/new/").status_code, 200 if portal == "admin" else 403)

import os, tempfile, pymupdf
from unittest.mock import patch
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from . import rag

def pdf(*pages):
    d = pymupdf.open()
    for t in pages:
        p = d.new_page()
        if t: p.insert_text((50,50), t)
    return d.tobytes()

class RagTests(TestCase):
    def test_extraction_keeps_pages_and_rejects_bad_files(self):
        self.assertEqual(rag.extract_chunks(pdf("", "Battery check"))[0], (2, "Battery check"))
        for bad in (pdf(""), b"not a pdf"):
            with self.assertRaises(ValueError): rag.extract_chunks(bad)

    def test_upload_retrieve_and_permissions(self):
        e = Equipment.objects.create(asset_id="V-01", name="Ventilator", department=Department.objects.create(name="ICU"))
        with tempfile.TemporaryDirectory() as tmp, override_settings(CHROMA_DIR=tmp, MEDIA_ROOT=tmp), patch("core.rag.embed", lambda t: [[1.0,0.0]]*len(t)):
            self.client.force_login(User.objects.create_user("s", role="staff"))
            self.assertEqual(self.client.post("/manuals/").status_code, 403)
            self.client.force_login(User.objects.create_user("a", role="admin"))
            self.client.post("/manuals/", {"equipment":e.pk,"title":"Guide","pdf":SimpleUploadedFile("g.pdf", pdf("Battery check"))})
            self.assertEqual(rag.retrieve("battery", e.pk)[0].page, 1)
            self.assertEqual(rag.retrieve("battery", e.pk + 1), [])
            with patch("core.rag.answer", return_value=("Check it [1]", [{"n":1,"title":"Guide","page":1}])):
                self.client.post("/assistant/", {"question":"battery?"})
            self.assertContains(self.client.get("/assistant/"), "Guide, page 1")
            fds = "/proc/self/fd"  # Linux only; on Windows the folder deletion itself checks this
            if os.path.isdir(fds):
                open_files = [os.path.realpath(os.path.join(fds, n)) for n in os.listdir(fds)]
                self.assertFalse([p for p in open_files if p.startswith(os.path.realpath(tmp))])

from types import SimpleNamespace as NS

@override_settings(GEMINI_API_KEY="test-key")
class GeminiTests(TestCase):
    def ask(self, **behaviour):
        chunk = NS(manual=NS(title="Guide"), page=7, text="Charge for 8 hours.")
        with patch("core.rag.retrieve", return_value=[chunk]), patch("core.rag.genai.Client") as client:
            call = client.return_value.models.generate_content
            call.configure_mock(**behaviour)
            try: return rag.answer("Charging time?")
            finally: self.assertEqual((call.call_count, call.call_args.kwargs["model"]), (1, "gemini-3.5-flash-lite"))

    def test_citations_and_refusals(self):
        self.assertEqual(self.ask(return_value=NS(text="8 hours [1]"))[1], [{"n":1,"title":"Guide","page":7}])
        for text in ("It is 8 hours.", rag.NOT_FOUND, None):
            self.assertEqual(self.ask(return_value=NS(text=text)), (rag.NOT_FOUND, []))

    def test_quota_and_missing_model_do_not_fall_back(self):
        for code, word in ((429, "limit"), (404, "No other model")):
            with self.assertRaisesMessage(rag.AssistantError, word):
                self.ask(side_effect=rag.errors.APIError(code, {"error":{"message":"x"}}))
