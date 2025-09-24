
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework import generics, status, views, filters
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
import secrets
from django.db.models import Sum, F

from .models import Item, Order, OrderItem, Cart, CartItem
from .serializers import (
    UserSerializer, ItemSerializer, OrderSerializer, ShopItemSerializer,
    InventoryItemSerializer, CartSerializer
)
from .permission import IsShopkeeper


# Authentication Views
class UserSignupView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [AllowAny]


class UserLoginView(views.APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        username = request.data.get('username')
        password = request.data.get('password')
        user = authenticate(username=username, password=password)
        if user and not user.is_staff:
            refresh = RefreshToken.for_user(user)
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            })
        return Response({'error': 'Invalid Credentials'}, status=status.HTTP_401_UNAUTHORIZED)


class AdminLoginView(views.APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        username = request.data.get('username')
        password = request.data.get('password')
        user = authenticate(username=username, password=password)
        if user and user.is_staff:
            refresh = RefreshToken.for_user(user)
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            })
        return Response({'error': 'Invalid Credentials or Not an Admin'}, status=status.HTTP_401_UNAUTHORIZED)


class ListItemView(generics.ListAPIView):
    queryset = Item.objects.all()
    serializer_class = InventoryItemSerializer
    permission_classes = [IsAuthenticated, IsShopkeeper]


class CreateItemView(generics.CreateAPIView):
    queryset = Item.objects.all()
    serializer_class = ItemSerializer
    permission_classes = [IsAuthenticated, IsShopkeeper]


class UpdateItemView(generics.UpdateAPIView):
    queryset = Item.objects.all()
    serializer_class = ItemSerializer
    permission_classes = [IsAuthenticated, IsShopkeeper]


class RestockItemView(generics.UpdateAPIView):
    queryset = Item.objects.all()
    serializer_class = ItemSerializer
    permission_classes = [IsAuthenticated, IsShopkeeper]

    def patch(self, request, *args, **kwargs):
        instance = self.get_object()
        quantity_to_add = request.data.get('quantity')
        if quantity_to_add is None:
            return Response({"error": "Quantity not provided"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            quantity_to_add = int(quantity_to_add)
            instance.quantity += quantity_to_add
            instance.save(update_fields=['quantity', 'restocked_at'])
            return Response(self.get_serializer(instance).data)
        except (ValueError, TypeError):
            return Response({"error": "Invalid quantity"}, status=status.HTTP_400_BAD_REQUEST)


class ViewUserOrdersView(generics.ListAPIView):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated, IsShopkeeper]


class RevenueView(views.APIView):
    permission_classes = [IsAuthenticated, IsShopkeeper]

    def get(self, request, *args, **kwargs):
        total_revenue = Order.objects.aggregate(total=Sum('total_price'))['total'] or 0
        return Response({'total_revenue': total_revenue})


class ShopListItemView(generics.ListAPIView):
    queryset = Item.objects.filter(quantity__gt=0)
    serializer_class = ShopItemSerializer
    permission_classes = [AllowAny]
    filter_backends = [filters.SearchFilter]
    search_fields = ['name', 'description']

    def get_queryset(self):
        queryset = super().get_queryset()
        category = self.request.query_params.get('category')
        price_range = self.request.query_params.get('price')

        if category:
            queryset = queryset.filter(category__iexact=category)
        if price_range:
            try:
                min_price, max_price = map(float, price_range.split('-'))
                queryset = queryset.filter(price__gte=min_price, price__lte=max_price)
            except ValueError:
                pass  # Ignore invalid price range format
        return queryset


class PastOrdersView(generics.ListAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)


class CreateOrderView(views.APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        item_id = request.data.get('item_id')
        quantity = request.data.get('quantity')
        try:
            item = Item.objects.get(id=item_id, quantity__gte=quantity)
        except Item.DoesNotExist:
            return Response({"error": "Item not found or insufficient stock"}, status=status.HTTP_404_NOT_FOUND)

        order_id = secrets.token_hex(3).upper()
        total_price = item.price * quantity
        order = Order.objects.create(user=request.user, order_id=order_id, total_price=total_price)
        OrderItem.objects.create(order=order, item=item, quantity=quantity)

        item.quantity -= quantity
        item.save()

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class CartView(views.APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cart, created = Cart.objects.get_or_create(user=request.user)
        serializer = CartSerializer(cart)
        return Response(serializer.data)

    def post(self, request):
        cart, created = Cart.objects.get_or_create(user=request.user)
        item_id = request.data.get('item_id')
        quantity = int(request.data.get('quantity', 1))

        try:
            item = Item.objects.get(id=item_id)
        except Item.DoesNotExist:
            return Response({'error': 'Item not found'}, status=status.HTTP_404_NOT_FOUND)

        cart_item, created = CartItem.objects.get_or_create(cart=cart, item=item)
        if not created:
            cart_item.quantity += quantity
        else:
            cart_item.quantity = quantity
        cart_item.save()

        return Response(CartSerializer(cart).data, status=status.HTTP_201_CREATED)

    def delete(self, request, item_id):
        cart = Cart.objects.get(user=request.user)
        try:
            cart_item = CartItem.objects.get(cart=cart, item_id=item_id)
            cart_item.delete()
        except CartItem.DoesNotExist:
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response(CartSerializer(cart).data)


class CheckoutView(views.APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        try:
            cart = Cart.objects.get(user=request.user)
        except Cart.DoesNotExist:
            return Response({"error": "Cart not found"}, status=status.HTTP_404_NOT_FOUND)

        cart_items = cart.cartitem_set.all()
        if not cart_items:
            return Response({"error": "Cart is empty"}, status=status.HTTP_400_BAD_REQUEST)

        total_price = 0
        order_items_to_create = []

        order_id = secrets.token_hex(3).upper()
        order = Order.objects.create(user=request.user, order_id=order_id, total_price=0)

        for cart_item in cart_items:
            item = cart_item.item
            if item.quantity < cart_item.quantity:
                order.delete()
                return Response({"error": f"Insufficient stock for {item.name}"}, status=status.HTTP_400_BAD_REQUEST)

            total_price += item.price * cart_item.quantity
            item.quantity -= cart_item.quantity
            item.save()

            order_items_to_create.append(
                OrderItem(order=order, item=item, quantity=cart_item.quantity)
            )

        order.total_price = total_price
        order.save()
        OrderItem.objects.bulk_create(order_items_to_create)

        cart_items.delete()

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
