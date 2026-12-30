from django.shortcuts import render, redirect
from .models import Subject, Teacher, Constraint, Classroom, TeacherAssignment, Timetable, TimetableEntry
from django.core.files.storage import FileSystemStorage
import openpyxl
from ortools.sat.python import cp_model
# Create your views here.

def is_numeric(value):
    try:
        float(value)
        return True
    except (ValueError, TypeError):
        return False   

def home(request):

    dataunavailable = False
    error_msg = 'Following Data Unavailable : '
    for i in [Subject, Teacher, Classroom, TeacherAssignment]:
        if not i.objects.exists():
            dataunavailable = True
            error_msg += f"| {i.__name__} |"


    fs = FileSystemStorage(location='media/teacher_assignments/', base_url='/media/teacher_assignments/')
    directory, files = fs.listdir('')
    print('Directory:', directory)
    print('Files:', files)
    filecontext = {}
    for f in files:
        filecontext[f] = fs.url(f)
        print(fs.url(f))
    timetables = Timetable.objects.all()
    teachers_assignments = TeacherAssignment.objects.all()
    context = {
        'timetables': timetables,
        'teachers_assignments': teachers_assignments,
        'teacher_assignments_exists': teachers_assignments.exists(),
        'classes':Classroom.objects.all(),
        'filecontext': filecontext,
        'error_msg': error_msg if dataunavailable else None,
        'classList':None
    }

    if not dataunavailable:
            all_classes = Classroom.objects.all()
            
            classList = {}
            for i in all_classes:
                x = f"Class: {i.classnumber}th | Section: {i.section} | Class Teacher: {str((i.ct)).title()}"
                classList[x] = [teachers for teachers in i.teachersAssignment.all()]
    
            context['classList'] = classList
    
    if request.method == 'POST' and request.FILES['myfile']:
        print('got a file')
        file = request.FILES['myfile']
        print(file)
        filename = fs.save(file.name, file)
        print(filename)
        uploaded_file_url = fs.url(filename)
        context['uploaded_file_url'] = uploaded_file_url
        context['filename'] = filename
        return redirect('home')

    for i in TeacherAssignment.objects.filter(teacher=Teacher.objects.filter(name='Ajayvir').first()):
        print(i)

    print("Moment of Truth :", 'ct' in 'teacher (ct)')
    
    return render(request, 'home.html', {**context})

def deleteFile(request, filename):
    fs = FileSystemStorage(location='media/teacher_assignments/', base_url='/media/teacher_assignments/')
    fs.delete(filename)
    return redirect('home')

def feedData(request, filename):
    for i in [Subject, Teacher, Classroom, TeacherAssignment]:
        i.objects.all().delete()

    fs = FileSystemStorage(location='media/teacher_assignments/', base_url='/media/teacher_assignments/')
    f = fs.open(filename)
    print(f)    
    data = []
    workbook = openpyxl.load_workbook(f,data_only=True)
    try:
        ws = workbook.active
        print(f"Worksheet title: {ws.title}")
        max_row = ws.max_row
        max_column = ws.max_column
        print(f"Max Row: {max_row}, Max Column: {max_column}")
        blank_rows = 0
        for row in range(1, max_row+1):
            row_data = []
            if blank_rows >= 10:
                print(f"Encountered 10 consecutive blank rows at row {row}. Stopping the loop.")
                break
            if all(ws.cell(row=row, column=col).value is None for col in range(1, max_column+1)):
                blank_rows += 1
                print(f"Row {row} is blank. Total blank rows so far: {blank_rows}")
                continue
            for col in range(1, max_column+1):
                blank_rows = 0  # Reset blank row counter since we found a non-blank row
                cell_value = ws.cell(row=row, column=col).value
                # print(f"Row {row}, Column {col}: {cell_value}")
                row_data.append(str(cell_value) if cell_value is not None else '') 
            data.append([x for x in row_data if x != ''])
        print('Loop Complete')
        for i in data:
            print(i)
    finally:
        workbook.close()
        indexes = []

        # data = [i  for i in data if i[0].strip().lower() != 'total']
        subjects = []
        for superindex, i in enumerate(data):
            if str(i[0]).strip().lower() == 'subject':
                indexes.append(superindex)
            else:
                sub = str(i[0]).strip().lower()
                if not sub in subjects:
                    subjects.append(sub)

        # indexes.append(len(data))
        print('indexes:', indexes)
            
        for key, i in enumerate(indexes):
            # print(f'running for {key+1}nth time')
            totalclasses = sum(1 for cell in data[i][2:] if cell.strip())   
            for classloop in range(totalclasses):
                classnumber = data[i][2+classloop]
                print("running for class", classnumber)
                classdigit = str(classnumber).strip().split('-')[0]
                section = str(classnumber).strip().split('-')[1].upper()
                
                classroom_model, _ = Classroom.objects.get_or_create(classnumber=classdigit, section = section)
                next_ind = indexes[key + 1] if key + 1 < len(indexes) else len(data)
                for j in range(0, (next_ind - i - 1)):
                    if j == 0:
                        continue
                    if len(data[i+j]) <= 2:
                        continue
                    try:
                        is_numeric(data[i+j][1])
                    except:
                        continue
                    if not is_numeric(data[i+j][1]):
                        continue
                    sub = None
                    multi = False
                    sublist = []
                    subModellist = []
                    teacherlist = []
                    subject_field = data[i+j][0].strip().lower()
    
                    try:
                        # print(f"i: {i} j: {j} classloop : {classloop} subject : {data[i+j][0]} teacher : {data[i+j][2+classloop]}")
                        teacher = data[i+j][2+classloop].strip().lower()
                        
                    except:
                        # print(f"i: {i} j: {j} classloop : {classloop} subject : {data[i+j][0]} teacher : {data[i+j][1+classloop]}")
                        teacher = data[i+j][1+classloop].strip().lower()
                    
                    multi_subject_field = False
                    if '/' in subject_field:
                        multi = True
                        multi_subject_field = True
                        sublist = subject_field.split('/')
                        for subject in sublist:
                            sub, _ = Subject.objects.get_or_create(name = subject.strip().lower())
                            subModellist.append(sub)
                    else:
                        sub, _ = Subject.objects.get_or_create(name = subject_field.strip().lower())

                    isCT = False
                    if '(ct)' in teacher:
                        print('found a ct----------------------', teacher, classnumber)
                        isCT = True
                        teacher = teacher.replace("(ct)", "").strip()

                    if '/' in teacher:
                        multi = True
                        teacherlist = teacher.split("/")
                        if multi_subject_field:
                            if len(teacherlist) == len(sublist):
                                for teacherlist_index, teacherlist_data in enumerate(teacherlist):
                                    teacher_model, _ = Teacher.objects.get_or_create(name = teacherlist_data.strip().lower())
                                    teacher_model.subject.add(subModellist[teacherlist_index])
                        else:
                            for teacher_name in teacherlist:
                                teacher_model, _ = Teacher.objects.get_or_create(name = teacher_name.strip().lower())
                                teacher_model.subject.add(sub)        

                    else:
                        teacher_model, _ = Teacher.objects.get_or_create(name = teacher)
                        teacher_model.subject.add(sub)

                    periods = data[i+j][1]
                    if int(classdigit) >= 11:
                        teacher_model.isPGT = True
                    if isCT:
                        classroom_model.ct = teacher_model
                        # print('classroom_model', classroom_model.ct)
                    classroom_model.save()
                    teacher_model.save()
                    # print(f"got teacher {teacher_model.name} for class {classdigit} and {type(classdigit)} | isPGT = {teacher_model.isPGT}")
                    teacherassignment_model, _ = TeacherAssignment.objects.get_or_create(classroom = classroom_model, teacher=teacher_model, subject=sub, periods_per_week = periods )
                    if multi:
                        print("multi Teacher Model////////////////////////////////////////////////////////")
                        teacherassignment_model.multi_teacher = True
                        for t in teacherlist:
                            teacherassignment_model.multi_teachers.add(Teacher.objects.filter(name = t.strip()).first())
                        for s in sublist:
                            teacherassignment_model.multi_subjects.add(Subject.objects.filter(name = s.strip()).first())
                        teacherassignment_model.save()
        # print(subjects)
        # return render(request, 'random.html', {'data': data})
    return redirect('home')



def verify_timetable(
    solver,
    slots,
    assignments,
    classes,
    days,
    periods,
    max_periods_per_day=6,
    max_consecutive_periods=4
):
    errors = []
    scheduled = []

    # Collect all scheduled assignments
    for (a, classnum, day, period), var in slots.items():

        if solver.value(var) == 1:
            scheduled.append({
                "assignment": a,
                "class": classnum,
                "day": day,
                "period": period,
                "teacher": assignments[a][2],
            })

    # 1. Verify total periods per assignment
    for a, val in assignments.items():

        actual = sum(
            1 for slot in scheduled
            if slot["assignment"] == a
        )

        required = val[0]

        if actual != required:
            errors.append(
                f"Assignment {a}: Expected {required} periods, got {actual}"
            )

    # 2. Verify one assignment per class per slot
    class_slots = {}

    for slot in scheduled:
        key = (slot["class"], slot["day"], slot["period"])

        class_slots.setdefault(key, []).append(slot["assignment"])

    for key, assigned in class_slots.items():

        if len(assigned) > 1:
            errors.append(
                f"Class {key[0]} has multiple assignments "
                f"on day {key[1]}, period {key[2]}: {assigned}"
            )

    # 3. Verify no teacher teaches multiple classes simultaneously
    teacher_slots = {}

    for slot in scheduled:
        key = (slot["teacher"], slot["day"], slot["period"])

        teacher_slots.setdefault(key, []).append(
            (slot["assignment"], slot["class"])
        )

    for key, assigned in teacher_slots.items():

        if len(assigned) > 1:
            errors.append(
                f"Teacher ID {key[0]} has simultaneous assignments "
                f"on day {key[1]}, period {key[2]}: {assigned}"
            )

    # 4. Verify maximum periods per day
    teacher_daily_load = {}

    for slot in scheduled:
        key = (slot["teacher"], slot["day"])

        teacher_daily_load[key] = teacher_daily_load.get(key, 0) + 1

    for (teacher, day), total in teacher_daily_load.items():

        if total > max_periods_per_day:
            errors.append(
                f"Teacher ID {teacher} has {total} periods "
                f"on day {day}, maximum allowed: {max_periods_per_day}"
            )

    # 5. Verify maximum consecutive periods
    teacher_periods = {}

    for slot in scheduled:
        key = (slot["teacher"], slot["day"])

        teacher_periods.setdefault(key, set()).add(slot["period"])

    for (teacher, day), assigned_periods in teacher_periods.items():

        consecutive = 0

        for period in sorted(assigned_periods):

            if period == (previous_period + 1) if consecutive else False:
                consecutive += 1
            else:
                consecutive = 1

            if consecutive > max_consecutive_periods:
                errors.append(
                    f"Teacher ID {teacher} has more than "
                    f"{max_consecutive_periods} consecutive periods "
                    f"on day {day}"
                )
                break

            previous_period = period

    # 6. Print results
    print("\n========== TIMETABLE VERIFICATION ==========")

    if errors:
        print(f"\nFAILED: {len(errors)} errors found.\n")

        for error in errors:
            print("ERROR:", error)

    else:
        print("\nSUCCESS: All verification checks passed!")

    print("============================================\n")

    return len(errors) == 0


def createTimeTable(request):

    # new_timetable = Timetable.objects.create(
    #     academic_year = '2026-2027',
    #     version = (1 if Timetable.objects.all().first() is None else Timetable.objects.all().order_by("-version").first().version + 1)
    # )

    # for i in Timetable.objects.filter(is_active=True):
    #     if i == new_timetable:
    #         continue
    #     i.is_active = False
    #     i.save()

    new_timetable = Timetable.objects.get(academic_year = '2026-2027',version=1)
    all_classes = Classroom.objects.all()

    from collections import defaultdict

    teacher_load = defaultdict(int)
    class_load = defaultdict(int)

    for a in TeacherAssignment.objects.select_related(
        'teacher', 'classroom'
    ):
        teacher_load[a.teacher.name] += a.periods_per_week

        class_name = f"{a.classroom.classnumber}{a.classroom.section}"
        class_load[class_name] += a.periods_per_week

    print("\n===== TEACHER WORKLOAD =====")

    for teacher, load in teacher_load.items():
        print(teacher, load, "/ 36")

    print("\n===== CLASS WORKLOAD =====")

    for classroom, load in class_load.items():
        print(classroom, load, "/ 48")

    tableModel = cp_model.CpModel()

    days = range(6)
    periods = range(8)
    max_consecutive_periods = 4
    max_periods_per_day = 6
    classes = [str(classobj.classnumber)+classobj.section for classobj in Classroom.objects.all()]

    assignments = {
        assignment.id : [assignment.periods_per_week, assignment.teacher.name, assignment.teacher.id] for assignment in TeacherAssignment.objects.all()
    }

    # print(assignments)

    slots = {}

    for assignment, assignmentlist in assignments.items():
        for classnum in classes:
            # print(classnum[:-1])
            classnumvar = int(classnum[:-1])
            sectionvar = classnum[-1:]
            if TeacherAssignment.objects.get(id = assignment).classroom == Classroom.objects.filter(classnumber = classnumvar, section = sectionvar).first():
                for day in days:
                    for period in periods:
                        slots[assignment, classnum, day, period] = tableModel.new_bool_var(f"teacher_{assignmentlist[-2]}_class_{classnum}_day_{day}_period_{period}")

    # (hard) One assingment For same period, day and class
    for classnum in classes:
        for day in days:
            for period in periods:
                tableModel.add(
                    sum(
                        slots[a, classnum, day, period]
                        for a in assignments
                        if (a, classnum, day, period) in slots
                    ) <= 1
                )

    # (hard) Should have as much periods as required
    for a, val in assignments.items():
        tableModel.add(
                sum(
                    slots[a, classnum, day, period]
                    for classnum in classes
                    for day in days
                    for period in periods
                    if (a, classnum, day, period) in slots
                ) == val[0]
            )
    
    # (hard) No Simultanity of assignments
    for day in days:
        for period in periods:
            for teacher_id in set(val[-1] for val in assignments.values()):
                tableModel.add(
                    sum(
                        slots[a, classnum, day, period]
                        for a, val in assignments.items()
                        if val[-1] == teacher_id
                        for classnum in classes
                        if (a, classnum, day, period) in slots
                        ) <=1
                )

    # (hard) Not more than max consecutive periods
    for day in days:
        for teacher_id in set(val[-1] for val in assignments.values()):
            for start in range(len(periods) - max_consecutive_periods + 1):

                tableModel.add(
                    sum(
                        slots[a, classnum, day, p]
                        for a, val in assignments.items()
                        if val[-1] == teacher_id
                        for classnum in classes
                        for p in range(start, start + max_consecutive_periods + 1)
                        if (a, classnum, day, p) in slots
                    ) <= max_consecutive_periods
                )

    # (hard) not more than 6 periods per day
    for day in days:
        for teacher_id in set(val[-1] for val in assignments.values()):
            tableModel.add(
                sum(
                    slots[a, classnum, day, period]
                    for a, val in assignments.items()
                    if val[-1] == teacher_id
                    for classnum in classes
                    for period in periods
                    if (a, classnum, day, period) in slots
                ) <= max_periods_per_day
            )

    # (soft) Ct having first period
    first_period_cts = []
    for day in days:
        for classnum in classes:
            classModel = Classroom.objects.filter(classnumber = int(classnum[:-1]), section = classnum[-1:]).first()
            first_period_cts.extend(

                slots[a, classnum, day, 0]
                for a, val in assignments.items()
                if classModel.ct_id == val[-1]
                if (a, classnum, day, 0) in slots
            )

    # (soft) Have atleast one assignment of each subject per day (distribute throughout the week)
    one_assignment_reward = []
    for c in classes:
        for day in days:
            for a in assignments:
                assignment_per_day = [
                    slots[a, c, day, p]
                    for p in periods
                    if (a, c, day, p) in slots
                ]
                present = tableModel.new_bool_var("blah")

                tableModel.add(
                    sum(assignment_per_day) >= 1
                ).only_enforce_if(present)

                tableModel.add(
                    sum(assignment_per_day) == 0
                ).only_enforce_if(present.Not())
                one_assignment_reward.append(5*present)

    # (soft) To make the timetable more regular, maximize assignments recurring on same period on different days
    repetition_reward = [] 
    for classnum in classes:
        for a in assignments:
            # recurring_assignments = []
            for p in periods:
                for d1 in days:
                    for d2 in days:
                        if d1 >= d2:
                            continue

                        if (a, classnum, d1, p) not in slots or (a, classnum, d2, p) not in slots:
                            continue

                        recurring = tableModel.new_bool_var(
                            f"recurring_{a}"
                        )

                        tableModel.add_bool_and(
                            slots[a, classnum, d1, p],
                            slots[a, classnum, d2, p]
                        ).only_enforce_if(recurring)

                        tableModel.add_bool_or(
                            slots[a, classnum, d1, p].Not(),
                            slots[a, classnum, d2, p].Not()
                        ).only_enforce_if(recurring.Not())

                        repetition_reward.append(recurring)
    
    tableModel.maximize(
        100 * sum(one_assignment_reward)
        + 5 * sum(repetition_reward) 
        + 101 * sum(first_period_cts)
        )
    
    solver = cp_model.CpSolver()

    # Solver settings
    solver.parameters.max_time_in_seconds = 30
    solver.parameters.num_search_workers = 8

    # Solve
    status = solver.solve(tableModel)

    print("Solver status:", solver.status_name(status))

    timetable = {}

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):

        for classnum in classes:

            timetable[classnum] = {}

            for day in days:

                timetable[classnum][day] = {}

                for period in periods:

                    assigned = None

                    for assignment, c, d, p in slots:

                        if c == classnum and d == day and p == period:

                            if solver.value(slots[assignment, c, d, p]):

                                assigned = {
                                    "assignment_id": assignment,
                                    "subject": TeacherAssignment.objects.get(
                                        id=assignment
                                    ).subject.name,
                                    "teacher": assignments[assignment][1]
                                }

                                break

                    timetable[classnum][day][period] = assigned

    else:
        print("No feasible timetable found.")
        print(solver.response_stats())

    verify_timetable(solver, slots, assignments, classes, days, periods)

    # Teacherwise timetable
    teacherwise_timetable = {}

    for teacher_id, teacher_data in {
        val[-1]: val[1] for val in assignments.values()
    }.items():

        teacherwise_timetable[teacher_id] = {
            "name": teacher_data,
            "days": {
                day: {period: None for period in periods}
                for day in days
            }
        }

    for classnum, day_data in timetable.items():
        for day, period_data in day_data.items():
            for period, assignment in period_data.items():

                if assignment:
                    teacher_id = assignments[assignment["assignment_id"]][-1]

                    teacherwise_timetable[teacher_id]["days"][day][period] = {
                        "class": classnum,
                        "subject": assignment["subject"]
                    }
    
    classList = {}
    for i in all_classes:
        x = f"Class: {i.classnumber}th | Section: {i.section} | Class Teacher: {str((i.ct)).title()}"
        classList[x] = [teachers for teachers in i.teachersAssignment.all()]

    context = {
        'new_timetable':new_timetable,
        'classList':classList,
        'timetable':timetable,
        'period_range': periods,
        'days':['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
        'teacherwise_timetable': teacherwise_timetable,
        'period_range': periods,    
    }
    return render(request, 'random.html', {**context})
