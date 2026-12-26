from django.contrib.auth.models import AbstractUser
from django.db import models as m

def fk(to, delete=m.CASCADE, **kw): return m.ForeignKey(to, delete, **kw)
def opt(to): return fk(to, m.SET_NULL, null=True, blank=True, related_name="+")
class Stamped(m.Model):
    created_at = m.DateTimeField(auto_now_add=True)
    updated_at = m.DateTimeField(auto_now=True)
    class Meta: abstract = True

class User(AbstractUser):
    ROLES = [("admin","Administrator"),("engineer","Maintenance Engineer"),("staff","Equipment User")]
    role = m.CharField(max_length=10, choices=ROLES, default="staff")
    @property
    def portal(self): return "admin" if self.is_admin else self.role
    @property
    def portal_name(self): return {"admin":"Administrator","engineer":"Maintenance Engineer","staff":"Hospital Staff"}[self.portal]
    @property
    def is_admin(self): return self.is_superuser or self.role == "admin"

class Department(Stamped):
    name = m.CharField(max_length=80, unique=True)
    def __str__(self): return self.name

class Equipment(Stamped):
    STATUS = [("operational","Operational"),("maintenance","Under maintenance"),("out","Out of service")]
    asset_id = m.CharField("Equipment ID", max_length=30, unique=True)
    name = m.CharField(max_length=120, db_index=True)
    department = fk(Department, m.PROTECT)
    manufacturer = m.CharField(max_length=100, blank=True)
    model_number = m.CharField(max_length=60, blank=True)
    status = m.CharField(max_length=12, choices=STATUS, default="operational", db_index=True)
    def __str__(self): return f"{self.asset_id} · {self.name}"

class MaintenanceRequest(Stamped):
    equipment = fk(Equipment, m.PROTECT)
    requested_by = fk(User, m.PROTECT)
    problem = m.TextField()
    priority = m.CharField(max_length=6, choices=[(x,x.title()) for x in ("low","medium","high")], default="medium")
    status = m.CharField(max_length=12, choices=[(x,x.replace("_"," ").title()) for x in ("pending","assigned","in_progress","completed")], default="pending", db_index=True)

class EngineerAssignment(Stamped):
    request = fk(MaintenanceRequest)
    engineer = fk(User, limit_choices_to={"role":"engineer"})
    assigned_by = opt(User)

class MaintenanceHistory(Stamped):
    request = fk(MaintenanceRequest)
    recorded_by = opt(User)
    observation = m.TextField()

class Manual(Stamped):
    equipment = fk(Equipment)
    title = m.CharField(max_length=200)
    pdf = m.FileField(upload_to="manuals/")
    uploaded_by = opt(User)

class ManualChunk(Stamped):
    manual = fk(Manual)
    page = m.PositiveIntegerField()
    position = m.PositiveIntegerField()
    text = m.TextField()
    class Meta: constraints = [m.UniqueConstraint(fields=["manual","position"], name="unique_chunk")]

class ChatSession(Stamped):
    user = fk(User)
    equipment = opt(Equipment)

class ChatMessage(Stamped):
    session = fk(ChatSession)
    sender = m.CharField(max_length=4, choices=[("user","User"),("ai","AI")])
    text = m.TextField()
    sources = m.JSONField(default=list, blank=True)
