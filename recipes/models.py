from django.db import models


class Recipe(models.Model):
    STYLE_CHOICES = [
        ('ipa', 'IPA'),
        ('pale_ale', 'Pale Ale'),
        ('stout', 'Stout'),
        ('porter', 'Porter'),
        ('lager', 'Lager'),
        ('pilsner', 'Pilsner'),
        ('wheat', 'Wheat Beer'),
        ('sour', 'Sour'),
        ('saison', 'Saison'),
        ('amber', 'Amber Ale'),
        ('brown', 'Brown Ale'),
        ('belgian', 'Belgian'),
        ('other', 'Other'),
    ]

    name = models.CharField(max_length=200)
    style = models.CharField(max_length=50, choices=STYLE_CHOICES)
    batch_size = models.DecimalField(
        max_digits=5, decimal_places=2, help_text='Batch size in gallons'
    )
    original_gravity = models.DecimalField(
        max_digits=4, decimal_places=3, help_text='Original gravity (e.g., 1.050)'
    )
    final_gravity = models.DecimalField(
        max_digits=4, decimal_places=3,
        blank=True, null=True,
        help_text='Final gravity (e.g., 1.010)'
    )
    description = models.TextField(blank=True)
    instructions = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    @property
    def abv(self):
        if self.final_gravity:
            return round((float(self.original_gravity) - float(self.final_gravity)) * 131.25, 1)
        return None

    @property
    def style_display(self):
        return dict(self.STYLE_CHOICES).get(self.style, self.style)


class Grain(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name='grains')
    name = models.CharField(max_length=200)
    amount = models.DecimalField(
        max_digits=5, decimal_places=2, help_text='Amount in pounds'
    )
    color = models.DecimalField(
        max_digits=5, decimal_places=1,
        blank=True, null=True,
        help_text='Color in Lovibond'
    )

    class Meta:
        ordering = ['-amount']

    def __str__(self):
        return f"{self.name} ({self.amount} lbs)"


class Fermentable(models.Model):
    """Non-grain fermentables like sugar, honey, maple syrup, etc."""
    TYPE_CHOICES = [
        ('sugar', 'Sugar'),
        ('honey', 'Honey'),
        ('syrup', 'Syrup'),
        ('extract', 'Malt Extract'),
        ('fruit', 'Fruit'),
        ('other', 'Other'),
    ]

    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name='fermentables')
    name = models.CharField(max_length=200)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='sugar')
    amount = models.DecimalField(
        max_digits=5, decimal_places=2, help_text='Amount in pounds'
    )
    color = models.DecimalField(
        max_digits=5, decimal_places=1,
        blank=True, null=True,
        help_text='Color in Lovibond (if applicable)'
    )
    addition_time = models.CharField(
        max_length=100, blank=True,
        help_text='When to add (e.g., "End of boil", "Secondary")'
    )

    class Meta:
        ordering = ['-amount']

    def __str__(self):
        return f"{self.name} ({self.amount} lbs)"


class Adjunct(models.Model):
    """Non-fermentable additions like Irish Moss, spices, finings, etc."""
    TYPE_CHOICES = [
        ('fining', 'Fining Agent'),
        ('spice', 'Spice'),
        ('herb', 'Herb'),
        ('flavor', 'Flavoring'),
        ('water_agent', 'Water Agent'),
        ('nutrient', 'Yeast Nutrient'),
        ('other', 'Other'),
    ]

    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name='adjuncts')
    name = models.CharField(max_length=200)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='other')
    amount = models.CharField(max_length=50, help_text='Amount (e.g., "1 tsp", "1 tablet")')
    addition_time = models.CharField(
        max_length=100, blank=True,
        help_text='When to add (e.g., "15 min", "Whirlpool", "Secondary")'
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.amount})"


class Hop(models.Model):
    USE_CHOICES = [
        ('boil', 'Boil'),
        ('dry_hop', 'Dry Hop'),
        ('whirlpool', 'Whirlpool'),
        ('first_wort', 'First Wort'),
    ]

    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name='hops')
    name = models.CharField(max_length=200)
    amount = models.DecimalField(
        max_digits=5, decimal_places=2, help_text='Amount in ounces'
    )
    alpha_acid = models.DecimalField(
        max_digits=4, decimal_places=1,
        blank=True, null=True,
        help_text='Alpha acid percentage'
    )
    boil_time = models.PositiveIntegerField(
        blank=True, null=True,
        help_text='Boil time in minutes'
    )
    use = models.CharField(max_length=20, choices=USE_CHOICES, default='boil')

    class Meta:
        ordering = ['-boil_time']

    def __str__(self):
        return f"{self.name} ({self.amount} oz)"


class Yeast(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name='yeasts')
    name = models.CharField(max_length=200)
    lab = models.CharField(max_length=100, blank=True)
    attenuation = models.DecimalField(
        max_digits=4, decimal_places=1,
        blank=True, null=True,
        help_text='Attenuation percentage'
    )
    temperature_low = models.PositiveIntegerField(
        blank=True, null=True,
        help_text='Low fermentation temperature (°F)'
    )
    temperature_high = models.PositiveIntegerField(
        blank=True, null=True,
        help_text='High fermentation temperature (°F)'
    )

    class Meta:
        verbose_name_plural = 'Yeasts'

    def __str__(self):
        return self.name

    @property
    def temperature_range(self):
        if self.temperature_low and self.temperature_high:
            return f"{self.temperature_low}°F - {self.temperature_high}°F"
        return None


class FermentationLog(models.Model):
    recipe = models.ForeignKey(
        Recipe, on_delete=models.CASCADE, related_name='fermentation_logs'
    )
    date = models.DateField()
    gravity = models.DecimalField(
        max_digits=4, decimal_places=3,
        blank=True, null=True,
        help_text='Gravity reading'
    )
    temperature = models.DecimalField(
        max_digits=4, decimal_places=1,
        blank=True, null=True,
        help_text='Temperature in °F'
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['date']

    def __str__(self):
        return f"{self.recipe.name} - {self.date}"
