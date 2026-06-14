from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .model_loader import ModelManager


class ModelListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        manager = ModelManager()
        models = manager.get_available_models()
        return Response({
            'models': models,
            'count': len(models),
        })
