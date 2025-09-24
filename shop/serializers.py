from django.contrib.auth.models import User
from rest_framework import serializers
from .models import *

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            password=validated_data['password']
        )
        Cart.objects.create(user=user)
        return user

    class Meta:
        model = User
        fields = ('id', 'username', 'password')

class ItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = Item
        fields = '__all__'

class ShopItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = Item
        fields = ('id', 'name', 'description', 'category', 'price')

class InventoryItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = Item
        fields = ('id', 'name', 'created_at', 'restocked_at', 'quantity')


class OrderItemSerializer(serializers.ModelSerializer):
    item = serializers.ReadOnlyField(source='item.name')

    class Meta:
        model = OrderItem
        fields = ('item', 'quantity')

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    user = serializers.ReadOnlyField(source='user.username')

    class Meta:
        model = Order
        fields = ('order_id', 'user', 'created_at', 'items', 'total_price')

class CartItemSerializer(serializers.ModelSerializer):
    item = ShopItemSerializer(read_only=True)
    item_id = serializers.PrimaryKeyRelatedField(
        queryset=Item.objects.all(), source='item', write_only=True
    )

    class Meta:
        model = CartItem
        fields = ('item', 'item_id', 'quantity')


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(source='cartitem_set', many=True, read_only=True)
    total_price = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ('id', 'user', 'items', 'total_price')

    def get_total_price(self, obj):
        return sum(cart_item.item.price * cart_item.quantity for cart_item in obj.cartitem_set.all())
