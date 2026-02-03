from django.contrib import admin

from .models import Adjunct, Fermentable, FermentationLog, Grain, Hop, Recipe, Yeast


class GrainInline(admin.TabularInline):
    model = Grain
    extra = 1


class FermentableInline(admin.TabularInline):
    model = Fermentable
    extra = 0


class AdjunctInline(admin.TabularInline):
    model = Adjunct
    extra = 0


class HopInline(admin.TabularInline):
    model = Hop
    extra = 1


class YeastInline(admin.TabularInline):
    model = Yeast
    extra = 1


class FermentationLogInline(admin.TabularInline):
    model = FermentationLog
    extra = 0
    ordering = ['-date']


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ['name', 'style', 'batch_size', 'original_gravity', 'abv', 'created_at']
    list_filter = ['style', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [GrainInline, FermentableInline, HopInline, AdjunctInline, YeastInline, FermentationLogInline]

    fieldsets = (
        (None, {
            'fields': ('name', 'style', 'batch_size')
        }),
        ('Gravity', {
            'fields': ('original_gravity', 'final_gravity')
        }),
        ('Details', {
            'fields': ('description', 'instructions'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Grain)
class GrainAdmin(admin.ModelAdmin):
    list_display = ['name', 'recipe', 'amount', 'color']
    list_filter = ['recipe']
    search_fields = ['name']


@admin.register(Hop)
class HopAdmin(admin.ModelAdmin):
    list_display = ['name', 'recipe', 'amount', 'alpha_acid', 'boil_time', 'use']
    list_filter = ['recipe', 'use']
    search_fields = ['name']


@admin.register(Yeast)
class YeastAdmin(admin.ModelAdmin):
    list_display = ['name', 'recipe', 'lab', 'attenuation']
    list_filter = ['recipe', 'lab']
    search_fields = ['name', 'lab']


@admin.register(Fermentable)
class FermentableAdmin(admin.ModelAdmin):
    list_display = ['name', 'recipe', 'type', 'amount', 'addition_time']
    list_filter = ['recipe', 'type']
    search_fields = ['name']


@admin.register(Adjunct)
class AdjunctAdmin(admin.ModelAdmin):
    list_display = ['name', 'recipe', 'type', 'amount', 'addition_time']
    list_filter = ['recipe', 'type']
    search_fields = ['name']


@admin.register(FermentationLog)
class FermentationLogAdmin(admin.ModelAdmin):
    list_display = ['recipe', 'date', 'gravity', 'temperature']
    list_filter = ['recipe', 'date']
    date_hierarchy = 'date'
