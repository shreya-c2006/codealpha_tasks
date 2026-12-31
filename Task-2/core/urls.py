from django.urls import path
from . import views

urlpatterns = [
    path("", views.login_view, name="login"),
    path("login/", views.login_view, name="login"),

    path("register/", views.register_view, name="register"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("create-project/", views.create_project_view, name="create_project"),

    path(
        "project/<int:project_id>/edit/",
        views.edit_project_view,
        name="edit_project"
    ),
    path(
    "project/<int:project_id>/delete/",
    views.delete_project_view,
    name="delete_project"
),

    path(
        "project/<int:project_id>/tasks/",
        views.project_tasks_view,
        name="project_tasks"
    ),

    path(
        "project/<int:project_id>/add-member/",
        views.add_team_member_view,
        name="add_team_member"
    ),

    path("task/<int:task_id>/edit/", views.edit_task_view, name="edit_task"),
    path("task/<int:task_id>/delete/", views.delete_task_view, name="delete_task"),
    path("task/<int:task_id>/comment/", views.add_comment_view, name="add_comment"),
    path("task/<int:task_id>/update-status/", views.update_task_status_view, name="update_task_status"),

    path("logout/", views.logout_view, name="logout"),
]