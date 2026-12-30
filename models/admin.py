from django.contrib import admin
from .models import *
# Register your models here.

admin.site.register(Subject)
admin.site.register(Teacher)
admin.site.register(Constraint)
admin.site.register(Classroom)
admin.site.register(TeacherAssignment)
admin.site.register(Timetable)
admin.site.register(TimetableEntry) 