"""Mobile capability discovery and an explicit browser session, never a bearer token in a URL."""
import hashlib
from django.contrib.auth import authenticate, login, logout
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from native_api.views import auth_user
from .views import allowed

@never_cache
@require_GET
def capability(request):
    try:
        user=auth_user(request)
    except ValueError as exc:
        return JsonResponse({'error':str(exc)},status=401)
    enabled=allowed(user)
    return JsonResponse({'enabled':enabled,'role':('admin' if user.is_superuser else 'faculty') if enabled else None})

@never_cache
@csrf_protect
@require_http_methods(['GET','POST'])
def browser_login(request):
    error=''
    if request.method=='POST':
        username=request.POST.get('username','').strip(); password=request.POST.get('password','')
        key='internal-browser-login:'+hashlib.sha256((request.META.get('REMOTE_ADDR','')+':'+username.casefold()).encode()).hexdigest()
        if not 1<=len(username)<=150 or not 1<=len(password)<=1024:
            error='Enter valid credentials.'
        elif cache.get(key,0)>=15:
            error='Too many attempts. Try again later.'
        else:
            cache.set(key,cache.get(key,0)+1,900)
            user=authenticate(request,username=username,password=password)
            if user is not None and allowed(user):
                cache.delete(key)
                login(request,user)
                request.session.set_expiry(0)
                return redirect('internal_papers:home')
            error='Invalid credentials or Internal Paper Studio access is not enabled.'
    return render(request,'internal_papers/mobile_login.html',{'error':error})

@never_cache
@csrf_protect
@require_POST
def browser_logout(request):
    logout(request)
    return redirect('/api/mobile/v1/internal-browser/')
