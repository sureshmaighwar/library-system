"""URL routing for the library API."""

from django.urls import path

from .views import auth, dashboard, items, members, reservations, transactions

app_name = "library"

urlpatterns = [
    # --- auth -----------------------------------------------------------
    path("auth/register/", auth.RegisterView.as_view(), name="register"),
    path("auth/login/", auth.LoginView.as_view(), name="login"),
    path("auth/logout/", auth.LogoutView.as_view(), name="logout"),
    path("auth/session/", auth.SessionView.as_view(), name="session"),
    path("auth/refresh/", auth.RefreshView.as_view(), name="refresh"),
    # --- catalogue ------------------------------------------------------
    path("categories/", items.CategoryListView.as_view(), name="category-list"),
    path("items/", items.ItemListView.as_view(), name="item-list"),
    path("items/<int:pk>/", items.ItemDetailView.as_view(), name="item-detail"),
    path(
        "items/<int:pk>/restock/",
        items.RestockView.as_view(),
        name="item-restock",
    ),
    path(
        "items/<int:pk>/stock/",
        items.StockAdjustmentView.as_view(),
        name="item-stock",
    ),
    path("stock-logs/", items.StockLogListView.as_view(), name="stock-log-list"),
    # --- transactions ---------------------------------------------------
    path("borrow/", transactions.BorrowView.as_view(), name="borrow"),
    path("return/", transactions.ReturnView.as_view(), name="return"),
    path("renew/", transactions.RenewView.as_view(), name="renew"),
    path("fines/pay/", transactions.PayFineView.as_view(), name="pay-fine"),
    path("loans/my/", transactions.MyLoansView.as_view(), name="my-loans"),
    path("loans/all/", transactions.AllLoansView.as_view(), name="all-loans"),
    path(
        "loans/overdue/",
        transactions.OverdueLoansView.as_view(),
        name="overdue-loans",
    ),
    # --- reservations ---------------------------------------------------
    path("reservations/", reservations.ReserveView.as_view(), name="reserve"),
    path(
        "reservations/my/",
        reservations.MyReservationsView.as_view(),
        name="my-reservations",
    ),
    path(
        "reservations/<int:pk>/cancel/",
        reservations.CancelReservationView.as_view(),
        name="cancel-reservation",
    ),
    path(
        "items/<int:pk>/reservations/",
        reservations.ItemReservationsView.as_view(),
        name="item-reservations",
    ),
    # --- members --------------------------------------------------------
    path("members/", members.MemberListView.as_view(), name="member-list"),
    path(
        "members/<int:pk>/",
        members.MemberDetailView.as_view(),
        name="member-detail",
    ),
    # --- dashboard and notifications -------------------------------------
    path(
        "dashboard/",
        dashboard.LibrarianDashboardView.as_view(),
        name="dashboard",
    ),
    path(
        "notifications/",
        members.NotificationListView.as_view(),
        name="notification-list",
    ),
    path(
        "notifications/<int:pk>/read/",
        members.MarkNotificationReadView.as_view(),
        name="notification-read",
    ),
]
