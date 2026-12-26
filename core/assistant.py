import logging
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from . import rag
from .models import *

class ManualForm(forms.ModelForm):
    class Meta:
        model = Manual
        fields = ["equipment","title","pdf"]
    def clean_pdf(self):
        f = self.cleaned_data["pdf"]
        if f.size > 20*1024*1024: raise forms.ValidationError("Maximum size is 20 MB.")
        try: self.pairs = rag.extract_chunks(f.read())
        except ValueError as e: raise forms.ValidationError(str(e))
        f.seek(0)
        return f

@login_required
def manuals(request):
    form = ManualForm(request.POST or None, request.FILES or None)
    if request.method == "POST":
        if not request.user.is_admin: raise PermissionDenied
        if form.is_valid():
            try:
                with transaction.atomic():
                    form.instance.uploaded_by = request.user
                    rag.index_manual(form.save(), form.pairs)
                messages.success(request, "Manual uploaded and indexed.")
                return redirect("manuals")
            except Exception:
                logging.exception("Indexing failed")
                messages.error(request, "Indexing failed. Check the server window for details.")
    q = request.GET.get("q","")
    return render(request, "manuals.html", {"form":form,"q":q,"items":Manual.objects.select_related("equipment").filter(title__icontains=q).order_by("-created_at")})

@login_required
def chat(request):
    chosen = request.POST.get("equipment") or request.GET.get("equipment","")
    equipment = get_object_or_404(Equipment, pk=chosen) if chosen.isdigit() else None
    session = ChatSession.objects.filter(user=request.user, equipment=equipment).first()
    question = request.POST.get("question","").strip()[:1000]
    if request.method == "POST" and question:
        try:
            text, sources = rag.answer(question, equipment.pk if equipment else None)
            session = session or ChatSession.objects.create(user=request.user, equipment=equipment)
            session.chatmessage_set.create(sender="user", text=question)
            session.chatmessage_set.create(sender="ai", text=text, sources=sources)
            return redirect(f"{request.path}?equipment={chosen}")
        except rag.AssistantError as e:
            messages.error(request, str(e))
        except Exception:
            logging.exception("Assistant failed")
            messages.error(request, "The assistant is unavailable. Check your internet connection and the server window.")
    return render(request, "chat.html", {"history":session.chatmessage_set.order_by("pk") if session else [],
        "items":Equipment.objects.order_by("asset_id"),"chosen":chosen,"question":question})
