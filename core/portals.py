from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView
from django.core.exceptions import ValidationError

PORTALS = {
    "admin": ("Administrator", "shield-lock", "Manage the equipment register, departments and engineer assignments."),
    "engineer": ("Maintenance Engineer", "tools", "See your assigned jobs, record observations and close work."),
    "staff": ("Hospital Staff", "hospital", "Find equipment, report a problem and follow its progress."),
}

class PortalForm(AuthenticationForm):
    portal = None
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.portal != self.portal:
            raise ValidationError("This account cannot sign in here. Choose the login for your role.")

class PortalLogin(LoginView):
    template_name = "login.html"
    role = "staff"
    def get_form_class(self):
        return type("Form", (PortalForm,), {"portal": self.role})
    def get_context_data(self, **kw):
        name, icon, text = PORTALS[self.role]
        return super().get_context_data(role=self.role, name=name, icon=icon, text=text, **kw)
