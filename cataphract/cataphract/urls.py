from django.urls import path, include
from . import views
from rest_framework import routers


router = routers.DefaultRouter()
router.register(r'commanders', views.CommanderViewSet)

urlpatterns = [
    path("", views.index, name="index"),
    path("actions/sendMessage/<int:discordid>/<int:channelid>/<int:recievingcommander>", views.SendMessage.as_view()),
    path("actions/transferSupplies/<int:discordid>/<int:channelid>/<int:recievingcommander>", views.TransferSupplies.as_view()),
    path("actions/transferWagons/<int:discordid>/<int:channelid>/<int:recievingcommander>", views.TransferWagons.as_view()),
    path("actions/transferDetachment/<int:discordid>/<int:channelid>/<int:recievingcommander>", views.TransferDetachments.as_view()),
    path("calculaterecruit/<int:discordid>/<int:channelid>", views.CalculateRecruit.as_view()),
    path("commandersheet/<int:discordid>/<int:channelid>", views.Commandersheet.as_view()),
    path("ordercontextcheck/<int:discordid>/<int:channelid>", views.ContextCheck.as_view()),
    path("orders/orderlilst/<int:discordid>/<int:channelid>", views.OrderList.as_view()),
    path("mapimage/<int:discordid>/<int:channelid>", views.CommanderMap.as_view()),
    path("moralecheck/<int:discordid>/<int:channelid>", views.MoraleCheck.as_view()), #TODO: Referee should only be able to make this call about an army
    path("tick/", views.Tick.as_view()),
    path("api/", include(router.urls)),
    path('api-auth/', include('rest_framework.urls', namespace='rest_framework'))
]