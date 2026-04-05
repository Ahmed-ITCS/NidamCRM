from django.urls import path
from rest_framework.routers import DefaultRouter
from .api_views import InvoiceViewSet, PaymentViewSet

router = DefaultRouter()
router.register('', InvoiceViewSet)
router.register('payments', PaymentViewSet)

urlpatterns = router.urls
