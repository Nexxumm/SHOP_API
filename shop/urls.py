from django.urls import path
from .views import *

urlpatterns = [
    # Auth
    path('auth/user/signup/', UserSignupView.as_view(), name='user-signup'),
    path('auth/user/login/', UserLoginView.as_view(), name='user-login'),
    path('auth/admin/login/', AdminLoginView.as_view(), name='admin-login'),

    # Inventory
    path('inventory/list/', ListItemView.as_view(), name='inventory-list'),
    path('inventory/new/', CreateItemView.as_view(), name='inventory-create'),
    path('inventory/update/<int:pk>/', UpdateItemView.as_view(), name='inventory-update'),
    path('inventory/restock/<int:pk>/', RestockItemView.as_view(), name='inventory-restock'),
    path('inventory/orders/', ViewUserOrdersView.as_view(), name='inventory-orders'),
    path('inventory/revenue/', RevenueView.as_view(), name='inventory-revenue'),

    # Shop
    path('shop/list/', ShopListItemView.as_view(), name='shop-list'),

    # Orders
    path('orders/past/', PastOrdersView.as_view(), name='past-orders'),
    path('orders/new/', CreateOrderView.as_view(), name='new-order'),

    # Cart
    path('cart/info/', CartView.as_view(), name='cart-info'),
    path('cart/add/', CartView.as_view(), name='cart-add'),
    path('cart/remove/<int:item_id>/', CartView.as_view(), name='cart-remove'),
    path('cart/checkout/', CheckoutView.as_view(), name='cart-checkout'),
]
