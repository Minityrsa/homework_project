from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, render
from .models import Product, Category, Tag
from .forms import ProductForm


class ProductListView(ListView):
    """Список всех товаров + фильтр по категориям + пагинация"""
    model = Product
    template_name = 'catalog/product_list.html'
    context_object_name = 'products'
    paginate_by = 20


    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['categories'] = Category.objects.all()
        category_slug = self.request.GET.get('category')
        if category_slug:
            ctx['current_category'] = get_object_or_404(Category, slug=category_slug)
        return ctx

    def get_queryset(self):
        queryset = super().get_queryset().filter(status='published')
        
        # Фильтр по категории
        category_slug = self.request.GET.get('category')
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
            
        # Поиск по названию
        query = self.request.GET.get('q')
        if query:
            queryset = queryset.filter(name__icontains=query)
            
        return queryset


class ProductByTagView(ListView):
    """Товары по конкретному тегу + пагинация"""
    model = Product
    template_name = 'catalog/product_list.html'
    context_object_name = 'products'
    paginate_by = 20

    def get_queryset(self):
        query = self.request.GET.get('q')
        if query:
            self.queryset = self.queryset.filter(name__icontains=query)
        self.tag = get_object_or_404(Tag, slug=self.kwargs['slug'])
        return Product.objects.filter(tags=self.tag)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['categories'] = Category.objects.all()
        ctx['current_tag'] = self.tag
        return ctx


class ProductDetailView(DetailView):
    """Страница просмотра товара (записывает пользователя в viewed_by_users)"""
    model = Product
    template_name = 'catalog/product_detail.html'
    context_object_name = 'product'

    def get_object(self, queryset=None):
        product = super().get_object(queryset)
        if self.request.user.is_authenticated:
            product.viewed_by_users.add(self.request.user)
        return product


class ProductCreateView(LoginRequiredMixin, CreateView):
    """Добавление товара"""
    model = Product
    form_class = ProductForm
    template_name = 'catalog/product_form.html'
    success_url = reverse_lazy('product_list')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['title'] = 'Добавить товар'
        ctx['button_text'] = 'Сохранить товар'
        return ctx

    def form_valid(self, form):
        form.instance.seller = self.request.user
        form.instance.status = Product.Status.PENDING
        return super().form_valid(form)


class ProductUpdateView(LoginRequiredMixin, UpdateView):
    """Редактирование товара"""
    model = Product
    form_class = ProductForm
    template_name = 'catalog/product_form.html'
    success_url = reverse_lazy('product_list')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['title'] = 'Редактировать товар'
        ctx['button_text'] = 'Сохранить изменения'
        return ctx


class ProductDeleteView(LoginRequiredMixin, DeleteView):
    """Удаление товара с подтверждением"""
    model = Product
    template_name = 'catalog/product_confirm_delete.html'
    success_url = reverse_lazy('product_list')
    context_object_name = 'product'


from django.contrib import messages
from django.shortcuts import redirect
from django.views import View


class ToggleFavoriteView(LoginRequiredMixin, View):
    """Добавить/убрать товар из избранного"""

    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk)

        if request.user in product.favorited_by.all():
            product.favorited_by.remove(request.user)
            messages.info(request, f"«{product.name}» убран из избранного")
        else:
            product.favorited_by.add(request.user)
            messages.success(request, f"«{product.name}» добавлен в избранное ⭐")

        return redirect(request.META.get('HTTP_REFERER', 'product_list'))


def cart_view(request):
    """Страница корзины (данные берутся из localStorage на клиенте)"""
    return render(request, 'catalog/cart.html')


import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Order

@csrf_exempt
def create_order(request):
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return JsonResponse({'status': 'error', 'message': 'Необходимо войти в аккаунт'}, status=403)
        
        try:
            data = json.loads(request.body)
            items = data.get('items', [])
            total = data.get('total', 0)
            
            if not items:
                return JsonResponse({'status': 'error', 'message': 'Корзина пуста'}, status=400)

            order = Order.objects.create(
                user=request.user,
                total_price=total,
                items=json.dumps(items, ensure_ascii=False)
            )
            return JsonResponse({'status': 'success', 'order_id': order.id})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    return JsonResponse({'status': 'error', 'message': 'Метод не разрешен'}, status=405)


from django.contrib.auth.decorators import login_required

@login_required
def favorites_view(request):
    """Страница избранных товаров текущего пользователя"""
    products = request.user.favorite_products.all()
    return render(request, 'catalog/favorites.html', {'products': products})
