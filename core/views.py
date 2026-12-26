from django import forms
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q, ProtectedError
from django.shortcuts import render, redirect, get_object_or_404
from rest_framework import viewsets, serializers, permissions
from .models import *

class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ["username","first_name","last_name","email"]

class EquipmentForm(forms.ModelForm):
    class Meta:
        model = Equipment
        fields = "__all__"

def register(request):
    form = RegisterForm(request.POST or None)
    if form.is_valid():
        login(request, form.save())  # self-registration is always Equipment User
        return redirect("dashboard")
    return render(request, "form.html", {"form":form, "title":"Create account"})

@login_required
def dashboard(request):
    u = request.user
    qs = MaintenanceRequest.objects.all()
    if not u.is_admin:
        qs = qs.filter(engineerassignment__engineer=u).distinct() if u.role == "engineer" else qs.filter(requested_by=u)
    stats = [("Equipment", Equipment.objects.count()), ("Requests", qs.count())]
    stats += [(label, qs.filter(status=k).count()) for k,label in MaintenanceRequest._meta.get_field("status").choices]
    total = qs.count() or 1
    chart = [(label, n, round(n * 100 / total)) for label, n in stats[2:]]
    return render(request, "dashboard.html", {"chart":chart, "available":Equipment.objects.filter(status="operational").select_related("department")[:6],
        "stats":stats, "recent":qs.select_related("equipment").order_by("-updated_at")[:8],
        "by_status":Equipment.objects.values("status").annotate(n=Count("id"))})

@login_required
def equipment_list(request):
    items = Equipment.objects.select_related("department").order_by("asset_id")
    q, dept, status = (request.GET.get(k,"").strip() for k in ("q","department","status"))
    if q: items = items.filter(Q(name__icontains=q)|Q(asset_id__icontains=q))
    if dept.isdigit(): items = items.filter(department_id=dept)
    if status: items = items.filter(status=status)
    return render(request, "equipment.html", {"items":items,"departments":Department.objects.all(),"statuses":Equipment.STATUS,"q":q,"dept":dept,"status":status})

@login_required
def equipment_edit(request, pk=None):
    if not request.user.is_admin: raise PermissionDenied
    obj = get_object_or_404(Equipment, pk=pk) if pk else None
    form = EquipmentForm(request.POST or None, instance=obj)
    if form.is_valid():
        form.save(); messages.success(request, "Equipment saved.")
        return redirect("equipment")
    return render(request, "form.html", {"form":form,"title":"Edit equipment" if obj else "Register equipment"})

@login_required
def equipment_delete(request, pk):
    if not request.user.is_admin: raise PermissionDenied
    obj = get_object_or_404(Equipment, pk=pk)
    if request.method == "POST":
        try: obj.delete(); messages.success(request, "Equipment deleted.")
        except ProtectedError: messages.error(request, "It has maintenance records. Mark it out of service instead.")
        return redirect("equipment")
    return render(request, "form.html", {"title":f"Delete {obj}?"})

class AdminWrites(permissions.IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and (request.method in permissions.SAFE_METHODS or request.user.is_admin)
class EquipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Equipment
        fields = "__all__"
class EquipmentAPI(viewsets.ModelViewSet):
    queryset = Equipment.objects.order_by("asset_id")
    serializer_class = EquipmentSerializer
    permission_classes = [AdminWrites]
    def perform_destroy(self, obj):
        try: obj.delete()
        except ProtectedError: raise serializers.ValidationError("Equipment has maintenance records.")
