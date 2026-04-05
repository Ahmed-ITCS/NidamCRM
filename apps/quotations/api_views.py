from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import Quotation, QuotationItem
from .serializers import QuotationSerializer, QuotationItemSerializer


class QuotationViewSet(viewsets.ModelViewSet):
    queryset = Quotation.objects.all()
    serializer_class = QuotationSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ['reference', 'title', 'customer__company_name']

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class QuotationItemViewSet(viewsets.ModelViewSet):
    queryset = QuotationItem.objects.all()
    serializer_class = QuotationItemSerializer
    permission_classes = [IsAuthenticated]
