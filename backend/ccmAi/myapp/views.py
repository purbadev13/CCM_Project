from rest_framework.response import Response
from rest_framework.decorators import api_view
from django.views.decorators.csrf import csrf_exempt
from .models import Control, ControlAssessment
from .serializers import ControlSerializer, ControlAssessmentSerializer
from .chat_bot_service import answer_question


@api_view(["GET"])
def get_all_controls(request):
    controls = Control.objects.select_related(
        "data_source", "owner", "assessor", "data_source__owner"
    ).all()
    serializer = ControlSerializer(controls, many=True)
    return Response(serializer.data)


@api_view(["GET"])
def get_all_control_assessments(request):
    assessments = ControlAssessment.objects.select_related(
        "control", "control__data_source", "control__owner", "control__assessor"
    ).all()
    serializer = ControlAssessmentSerializer(assessments, many=True)
    return Response(serializer.data)

@csrf_exempt
@api_view(["POST"])
def chatbot_query(request):
    """
    POST payload: {"query": "How many controls are there?"}
    Response: {
      "ok": True,
      "expr": "Control.objects.count()",
      "result": {...}
    }
    """
    q = request.data.get("query", "")
    print(q)
    if not q:
        return Response({"error": "query is required"}, status= 200)

    out = answer_question(q)

    print(out)
    if not out.get("ok"):
        return Response(out, status= 200)
    return Response(out, status= 400)