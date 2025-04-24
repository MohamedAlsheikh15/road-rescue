from django.contrib.auth.decorators import login_required
from django.shortcuts import render

@login_required
def upload_diagnostic(request):
    return render(request, 'diagnostic/upload.html')
