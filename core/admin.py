from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import *
admin.site.register(User, type("A",(UserAdmin,),{"fieldsets":UserAdmin.fieldsets+(("Role",{"fields":["role"]}),),"list_display":["username","role","is_active"]}))
admin.site.register([Department, Equipment, MaintenanceRequest, EngineerAssignment, MaintenanceHistory])
