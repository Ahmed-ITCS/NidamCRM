from django.urls import path
from rest_framework.routers import DefaultRouter
from .api_views import QuotationViewSet, QuotationItemViewSet

router = DefaultRouter()
router.register('', QuotationViewSet)
router.register('items', QuotationItemViewSet)

urlpatterns = router.urls
