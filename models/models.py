from django.db import models
from uuid import uuid4

# Create your models here.

class Subject(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class Teacher(models.Model):
    name = models.CharField(max_length=100)
    subject = models.ManyToManyField(Subject, related_name='teachers')
    isPGT = models.BooleanField(default=False)
    max_classes = models.IntegerField(default=6)

    def __str__(self):
        return self.name

class Constraint(models.Model):

    class DayChoices(models.TextChoices):
        MONDAY = 'Monday', 'Monday'
        TUESDAY = 'Tuesday', 'Tuesday'
        WEDNESDAY = 'Wednesday', 'Wednesday'
        THURSDAY = 'Thursday', 'Thursday'
        FRIDAY = 'Friday', 'Friday'
        SATURDAY = 'Saturday', 'Saturday'

    class PeriodChoices(models.TextChoices):
        PERIOD_1 = '1', '1'
        PERIOD_2 = '2', '2'
        PERIOD_3 = '3', '3'
        PERIOD_4 = '4', '4'
        PERIOD_5 = '5', '5'
        PERIOD_6 = '6', '6'
        PERIOD_7 = '7', '7'
        PERIOD_8 = '8', '8'

    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name='constraints')
    day = models.CharField(max_length=10, choices=DayChoices.choices)

    period = models.CharField(max_length=1, choices=PeriodChoices.choices)
    is_permanent = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.teacher.name} - {self.day} - {self.period} - {'Permanent' if self.is_permanent else 'Temporary'}"

class Classroom(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    classnumber = models.IntegerField()
    section = models.CharField(max_length = 1)
    ct = models.ForeignKey(Teacher, related_name='class_teacher', on_delete=models.SET_NULL, null = True)

    def __str__(self):
        return f"{self.classnumber} - {self.section}"

class TeacherAssignment(models.Model):
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='teachersAssignment')
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name='assigned_teachers')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='assigned_subject')
    periods_per_week = models.PositiveIntegerField(default=0)
    multi_teacher = models.BooleanField(null=True, default=False)
    multi_subjects = models.ManyToManyField(Subject, related_name='multi_subjects')
    multi_teachers = models.ManyToManyField(Teacher, related_name='multi_teachers')

    def __str__(self):
        return f"{self.teacher.name} assigned to {self.subject.name} for class {self.classroom.classnumber}{self.classroom.section} ({self.id})"

# Timetable

class Timetable(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    academic_year = models.CharField(max_length=9)  # e.g., "2023-2024
    version = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.academic_year} - version {self.version}"

class TimetableEntry(models.Model):
    timetable = models.ForeignKey(Timetable, on_delete=models.PROTECT, related_name='entries')
    classroom = models.ForeignKey(Classroom, on_delete=models.PROTECT)
    teacher_assignment = models.ForeignKey(TeacherAssignment, on_delete=models.PROTECT, related_name='timetable_entries')
    day = models.CharField(max_length=10, choices=Constraint.DayChoices.choices)
    period = models.CharField(max_length=1, choices=Constraint.PeriodChoices.choices)

    class Meta:
        unique_together = ('timetable', 'classroom', 'day', 'period')

    def __str__(self):
        return f"{self.timetable.academic_year} - {self.classroom.classnumber}{self.classroom.section} - {self.day} - {self.period}"

