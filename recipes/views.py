from django.views.generic import DetailView, ListView

from .models import Recipe


class RecipeListView(ListView):
    model = Recipe
    template_name = 'recipes/recipe_list.html'
    context_object_name = 'recipes'
    paginate_by = 12

    def get_queryset(self):
        queryset = super().get_queryset()
        style = self.request.GET.get('style')
        if style:
            queryset = queryset.filter(style=style)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['styles'] = Recipe.STYLE_CHOICES
        context['current_style'] = self.request.GET.get('style', '')
        return context


class RecipeDetailView(DetailView):
    model = Recipe
    template_name = 'recipes/recipe_detail.html'
    context_object_name = 'recipe'
