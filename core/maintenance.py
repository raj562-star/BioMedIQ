from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from .models import *

class RequestForm(forms.ModelForm):
    class Meta:
        model = MaintenanceRequest
        fields = ["equipment","priority","problem"]

def visible(user):
    qs = MaintenanceRequest.objects.select_related("equipment").order_by("-updated_at")
    if user.is_admin: return qs
    if user.role == "engineer": return qs.filter(engineerassignment__engineer=user).distinct()
    return qs.filter(requested_by=user)

@login_required
def request_list(request):
    items, q, status = visible(request.user), request.GET.get("q","").strip(), request.GET.get("status","")
    if q: items = items.filter(Q(equipment__name__icontains=q)|Q(equipment__asset_id__icontains=q)|Q(problem__icontains=q))
    if status: items = items.filter(status=status)
    return render(request, "requests.html", {"items":items,"q":q,"status":status,"statuses":MaintenanceRequest._meta.get_field("status").choices})

@login_required
def request_new(request):
    form = RequestForm(request.POST or None)
    if form.is_valid():
        form.instance.requested_by = request.user
        r = form.save(); messages.success(request, "Request submitted.")
        return redirect("request_detail", r.pk)
    return render(request, "form.html", {"form":form,"title":"Report a problem"})

@login_required
@transaction.atomic
def request_detail(request, pk):
    r = get_object_or_404(visible(request.user), pk=pk)
    assignment = r.engineerassignment_set.select_related("engineer").first()
    mine = bool(assignment) and assignment.engineer == request.user and request.user.role == "engineer"
    engineers = User.objects.filter(role="engineer", is_active=True)
    if request.method == "POST":
        if r.status == "completed": raise PermissionDenied
        if "engineer" in request.POST and request.user.is_admin:
            eng = get_object_or_404(engineers, pk=request.POST["engineer"])
            r.engineerassignment_set.all().delete()
            EngineerAssignment.objects.create(request=r, engineer=eng, assigned_by=request.user)
            r.status, note = "assigned", f"Assigned to {eng.username}"
        elif mine and request.POST.get("status") in ("in_progress","completed") and request.POST.get("observation","").strip():
            r.status, note = request.POST["status"], request.POST["observation"].strip()
        else: raise PermissionDenied
        r.save()
        MaintenanceHistory.objects.create(request=r, recorded_by=request.user, observation=note)
        e = r.equipment
        if e.status != "out":
            busy = e.maintenancerequest_set.filter(status="in_progress").exists()
            e.status = "maintenance" if busy else "operational"; e.save()
        messages.success(request, "Request updated.")
        return redirect("request_detail", r.pk)
    return render(request, "request_detail.html", {"r":r,"assignment":assignment,"mine":mine,"engineers":engineers,"history":r.maintenancehistory_set.select_related("recorded_by").order_by("-created_at")})
