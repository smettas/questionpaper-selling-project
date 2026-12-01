from django.urls import path
from . import views
app_name='internal_papers'
urlpatterns=[path('',views.home,name='home'),path('create/',views.create,name='create')]
from . import workspace
urlpatterns += [path('assignment/<int:pk>/prepare/',workspace.workspace,name='prepare'),path('assignment/<int:pk>/questions/',workspace.questions,name='questions')]

from . import workflow
urlpatterns += [path('assignment/<int:pk>/save/',workflow.save,name='save'),path('assignment/<int:pk>/review/',workflow.review,name='review'),path('assignment/<int:pk>/decision/',workflow.decision,name='decision')]

from . import final_papers
urlpatterns += [path('paper/<int:pk>/final/',final_papers.final_page,name='final'),path('paper/<int:pk>/generate/',final_papers.generate,name='generate'),path('generated/<int:pk>/download/',final_papers.download,name='download_generated'),path('generated/<int:pk>/download/<str:name>/',final_papers.download,name='download_generated_file'),path('completed/',final_papers.completed,name='completed')]

from . import reassignment
urlpatterns += [path('assignment/<int:pk>/reassign/',reassignment.reassign,name='reassign')]

urlpatterns += [path('assignment/<int:pk>/auto/<str:action>/',workspace.auto_action,name='auto_prepare')]
