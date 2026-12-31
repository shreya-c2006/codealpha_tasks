from datetime import timedelta
from django.utils import timezone
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import (
    login,
    logout,
    authenticate,
    get_user_model,
)
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.db.models import Q
from django.views.decorators.http import require_POST

from .models import Project, Task, Comment,TaskActivity
from .forms import TaskForm

User = get_user_model()


# -----------------------------
# USER REGISTRATION
# -----------------------------

def register_view(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Registration successful!")
            return redirect("dashboard")
    else:
        form = UserCreationForm()

    return render(
        request,
        "core/register.html",
        {"form": form}
    )


# -----------------------------
# USER LOGIN
# -----------------------------

def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect("dashboard")

        messages.error(
            request,
            "Invalid username or password."
        )

    return render(request, "core/login.html")


# -----------------------------
# DASHBOARD
# -----------------------------

@login_required
def dashboard_view(request):
    projects = Project.objects.filter(
        Q(owner=request.user) |
        Q(members=request.user)
    ).distinct().order_by("-created_at")

    total_projects = projects.count()

    tasks = Task.objects.filter(project__in=projects)

    today = timezone.localdate()
    next_week = today + timedelta(days=7)

    overdue_tasks = tasks.filter(
        due_date__lt=today
    ).exclude(status="completed")

    upcoming_tasks = tasks.filter(
        due_date__gte=today,
        due_date__lte=next_week
    ).exclude(status="completed").order_by("due_date")

    project_list = list(projects[:5])

    for project in project_list:
        project.total_tasks = project.tasks.count()

        project.completed_tasks = project.tasks.filter(
            status="completed"
        ).count()

        project.progress_percentage = (
            round(project.completed_tasks * 100 / project.total_tasks)
            if project.total_tasks > 0 else 0
        )
        recent_activities = TaskActivity.objects.filter(
    task__project__in=projects
).select_related(
    "task", "user", "task__project"
).order_by("-created_at")[:10]

    context = {
        
        "projects": project_list,
        "total_projects": total_projects,
        "total_tasks": tasks.count(),
        "completed_tasks": tasks.filter(status="completed").count(),
        "pending_tasks": tasks.exclude(status="completed").count(),
        "in_progress_tasks": tasks.filter(status="progress").count(),
        "todo_tasks": tasks.filter(status="todo").count(),
        "overdue_count": overdue_tasks.count(),
        "recent_activities": recent_activities,
        "overdue_tasks": overdue_tasks.order_by("due_date")[:5],
        "upcoming_count": upcoming_tasks.count(),
        "upcoming_tasks": upcoming_tasks[:5],
    }

    return render(request, "core/dashboard.html", context)
# -----------------------------
# CREATE PROJECT
# -----------------------------

@login_required
def create_project_view(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        description = request.POST.get(
            "description", ""
        ).strip()

        if name:
            Project.objects.create(
                name=name,
                description=description,
                owner=request.user
            )

            messages.success(
                request,
                "Project created successfully!"
            )
            return redirect("dashboard")

        messages.error(
            request,
            "Project name is required."
        )

    return render(
        request,
        "core/create_project.html"
    )


# -----------------------------
# EDIT PROJECT
# -----------------------------

@login_required
def edit_project_view(request, project_id):
    project = get_object_or_404(
        Project,
        id=project_id,
        owner=request.user
    )

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        description = request.POST.get(
            "description", ""
        ).strip()

        if name:
            project.name = name
            project.description = description
            project.save()

            messages.success(
                request,
                "Project updated successfully!"
            )
            return redirect("dashboard")

        messages.error(
            request,
            "Project name is required."
        )

    return render(
        request,
        "core/edit_project.html",
        {"project": project}
    )


# -----------------------------
# PROJECT TASKS AND CREATE TASK
# -----------------------------
@login_required
def project_tasks_view(request, project_id):
    project = get_object_or_404(
        Project.objects.filter(
            Q(owner=request.user) | Q(members=request.user)
        ).distinct(),
        id=project_id
    )

    tasks = Task.objects.filter(
        project=project
    ).select_related(
        "assigned_to"
    ).prefetch_related(
        "comments__author",
        "activities__user"
    )

    # Search by task title
    search_query = request.GET.get("search", "").strip()

    if search_query:
        tasks = tasks.filter(title__icontains=search_query)

    # Filter by status
    status_filter = request.GET.get("status", "")

    if status_filter in ["todo", "progress", "completed"]:
        tasks = tasks.filter(status=status_filter)
    else:
        status_filter = ""

    # Filter by priority
    priority_filter = request.GET.get("priority", "")

    if priority_filter in ["low", "medium", "high"]:
        tasks = tasks.filter(priority=priority_filter)
    else:
        priority_filter = ""

    # Sort tasks
    sort_by = request.GET.get("sort", "newest")

    if sort_by == "oldest":
        tasks = tasks.order_by("created_at")

    elif sort_by == "due_soonest":
        tasks = tasks.order_by("due_date", "-created_at")

    elif sort_by == "due_latest":
        tasks = tasks.order_by("-due_date", "-created_at")

    elif sort_by in ["priority_high", "priority_low"]:
        from django.db.models import Case, When, IntegerField

        priority_order = Case(
            When(priority="high", then=1),
            When(priority="medium", then=2),
            When(priority="low", then=3),
            output_field=IntegerField()
        )

        if sort_by == "priority_high":
            tasks = tasks.annotate(
                priority_order=priority_order
            ).order_by("priority_order", "-created_at")
        else:
            tasks = tasks.annotate(
                priority_order=priority_order
            ).order_by("-priority_order", "-created_at")

    else:
        sort_by = "newest"
        tasks = tasks.order_by("-created_at")

    # Create a new task
    if request.method == "POST":
        form = TaskForm(request.POST, project=project)

        if form.is_valid():
            task = form.save(commit=False)
            task.project = project
            task.save()

            # Record task creation activity
            TaskActivity.objects.create(
                task=task,
                user=request.user,
                message=f"{request.user.username} created this task."
            )

            messages.success(
                request,
                "Task created successfully!"
            )

            return redirect(
                "project_tasks",
                project_id=project.id
            )
    else:
        form = TaskForm(project=project)

    context = {
        "project": project,
        "tasks": tasks,
        "form": form,
        "search_query": search_query,
        "status_filter": status_filter,
        "priority_filter": priority_filter,
        "sort_by": sort_by,
    }

    return render(
        request,
        "core/tasks.html",
        context
    )

# -----------------------------
# ADD TEAM MEMBER
# -----------------------------

@login_required
@require_POST
def add_team_member_view(request, project_id):
    project = get_object_or_404(
        Project,
        id=project_id,
        owner=request.user
    )

    username = request.POST.get(
        "username", ""
    ).strip()

    if not username:
        messages.error(
            request,
            "Please enter a username."
        )
        return redirect(
            "project_tasks",
            project_id=project.id
        )

    try:
        member = User.objects.get(
            username__iexact=username
        )
    except User.DoesNotExist:
        messages.error(
            request,
            "User not found. Ask them to register first."
        )
        return redirect(
            "project_tasks",
            project_id=project.id
        )

    if member.id == request.user.id:
        messages.error(
            request,
            "You are already the project owner."
        )
    elif project.members.filter(
        id=member.id
    ).exists():
        messages.warning(
            request,
            "This member is already in the project."
        )
    else:
        project.members.add(member)
        messages.success(
            request,
            "Team member added successfully!"
        )

    return redirect(
        "project_tasks",
        project_id=project.id
    )


# -----------------------------
# EDIT TASK
# -----------------------------

@login_required
def edit_task_view(request, task_id):
    task = get_object_or_404(
        Task.objects.filter(
            Q(project__owner=request.user) |
            Q(project__members=request.user)
        ).distinct(),
        id=task_id
    )

    project = task.project

    if request.method == "POST":
        form = TaskForm(
            request.POST,
            instance=task,
            project=project
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Task updated successfully!"
            )

            return redirect(
                "project_tasks",
                project_id=project.id
            )
    else:
        form = TaskForm(
            instance=task,
            project=project
        )

    return render(
        request,
        "core/edit_task.html",
        {
            "form": form,
            "task": task,
            "project": project,
        }
    )


# -----------------------------
# DELETE TASK
# -----------------------------

@login_required
@require_POST
def delete_task_view(request, task_id):
    task = get_object_or_404(
        Task.objects.filter(
            project__owner=request.user
        ),
        id=task_id
    )

    project_id = task.project_id
    task.delete()

    messages.success(
        request,
        "Task deleted successfully!"
    )

    return redirect(
        "project_tasks",
        project_id=project_id
    )


# -----------------------------
# ADD COMMENT
# -----------------------------

@login_required
@require_POST
def add_comment_view(request, task_id):
    task = get_object_or_404(
        Task.objects.filter(
            Q(project__owner=request.user) |
            Q(project__members=request.user)
        ).distinct(),
        id=task_id
    )

    content = request.POST.get("content", "").strip()

    if content:
        Comment.objects.create(
            task=task,
            author=request.user,
            content=content
        )

        TaskActivity.objects.create(
            task=task,
            user=request.user,
            message=f"{request.user.username} added a comment."
        )

        messages.success(request, "Comment added successfully!")
    else:
        messages.error(request, "Please enter a comment.")

    return redirect(
        "project_tasks",
        project_id=task.project_id
    )
# -----------------------------
# UPDATE TASK STATUS
# -----------------------------

@login_required
@require_POST
def update_task_status_view(request, task_id):
    task = get_object_or_404(
        Task.objects.filter(
            Q(project__owner=request.user) |
            Q(project__members=request.user)
        ).distinct(),
        id=task_id
    )

    new_status = request.POST.get("status")

    if new_status in ["todo", "progress", "completed"]:

        old_status = task.get_status_display()

        task.status = new_status
        task.save(update_fields=["status"])

        new_status_display = task.get_status_display()

        if old_status != new_status_display:
            TaskActivity.objects.create(
                task=task,
                user=request.user,
                message=(
                    f"{request.user.username} changed status "
                    f"from {old_status} to {new_status_display}."
                )
            )

        messages.success(
            request,
            "Task status updated!"
        )
    else:
        messages.error(
            request,
            "Invalid task status."
        )

    return redirect(
        "project_tasks",
        project_id=task.project_id
    )
# -----------------------------
# LOGOUT
# -----------------------------

@login_required
def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("login")

    return redirect("dashboard")
@login_required
@require_POST
def delete_project_view(request, project_id):
    project = get_object_or_404(
        Project,
        id=project_id,
        owner=request.user
    )

    project.delete()

    messages.success(
        request,
        "Project deleted successfully!"
    )

    return redirect("dashboard")