from django.urls import path
from rest_framework.routers import DefaultRouter
from .api_views import CustomerViewSet, ContactViewSet, InteractionViewSet, ProductViewSet

router = DefaultRouter()
router.register('customers', CustomerViewSet)
router.register('contacts', ContactViewSet)
router.register('interactions', InteractionViewSet)
router.register('products', ProductViewSet)

urlpatterns = router.urls
