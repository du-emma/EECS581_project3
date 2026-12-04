# Owner: Ellie, Emma
# One shelf row used by aisle_view. Slots hold DB item dicts (name, price, stock).

import pygame
import os
import config

OUT_OF_STOCK = (200, 40, 40)
HOVER_BORDER = (45, 45, 90)       # darker outline while hovered
CLICK_FILL = (255, 255, 255)      # brief flash fill on click
CLICK_FLASH_SECONDS = 0.18

ITEM_ICON_FILES = {
    "milk": "milk.PNG",
    "eggs": "egg.PNG",
    "cheese": "cheese.PNG",
    "butter": "butter.PNG",
    "yogurt": "yogurt.PNG",
    "cream cheese": "cream_cheese.PNG",
    "sour cream": "sour_cream.PNG",
    "heavy cream": "heavy_cream.PNG",
    "cottage cheese": "cottage_cheese.PNG",
    "whipped cream": "whipped cream.PNG",
    "string cheese": "string_cheese.PNG",
    "half and half": "half_and_half.PNG",
    "greek yogurt": "greek_yogurt.PNG",
    "almond milk": "almond_milk.PNG",
    "shredded cheese": "shredded_cheese.PNG",
    "chicken": "chicken.PNG",
    "beef": "beef.PNG",
    "pork": "pork.PNG",
    "turkey": "turkey.PNG",
    "salmon": "salmon.PNG",
    "bacon": "bacon.PNG",
    "sausage": "sausage.PNG",
    "ham": "ham.PNG",
    "ground turkey": "ground_turkey.PNG",
    "shrimp": "shrimp.PNG",
    "tilapia": "tilapia.PNG",
    "steak": "steak.PNG",
    "chicken wings": "chicken_wing.PNG",
    "hot dogs": "hot_dog.PNG",
    "deli turkey": "deli_turkey.PNG",
    "flour": "flour.PNG",
    "sugar": "sugar.PNG",
    "baking soda": "baking_soda.PNG",
    "vanilla": "vanilla.PNG",
    "chocolate chips": "choc_chips.PNG",
    "brown sugar": "brown_sugar.PNG",
    "baking powder": "baking_powder.PNG",
    "cocoa powder": "cocoa_powder.PNG",
    "cake mix": "cake_mix.PNG",
    "frosting": "frosting.PNG",
    "yeast": "yeast.PNG",
    "cornmeal": "cornmeal.PNG",
    "powdered sugar": "powder.PNG",
    "vegetable oil": "vegetable_oil.PNG",
    "sprinkles": "sprinkles.PNG",
    "apples": "apple.png",
    "apple": "apple.png",
    "lettuce": "lettuce.PNG",
    "celery": "celery.PNG",
    "carrots": "carrot.PNG",
    "carrot": "carrot.PNG",
    "bananas": "banana.PNG",
    "banana": "banana.PNG",
    "oranges": "orange.PNG",
    "orange": "orange.PNG",
    "tomatoes": "tomato.PNG",
    "tomato": "tomato.PNG",
    "potatoes": "potato.PNG",
    "potato": "potato.PNG",
    "onions": "onion.PNG",
    "onion": "onion.PNG",
    "broccoli": "broccoli.PNG",
    "spinach": "spinach.PNG",
    "cucumbers": "cucumber.PNG",
    "cucumber": "cucumber.PNG",
    "grapes": "grapes.PNG",
    "strawberries": "strawberry.PNG",
    "strawberry": "strawberry.PNG",
    "avocado": "avocado.png",
    "avocados": "avocado.png",
}


class Shelf:
    def __init__(self, x, y, width, slots=5, slot_h=90):
        self.x, self.y = x, y
        self.gap = int(width * 0.03)
        self.slot_w = (width - self.gap * (slots - 1)) // slots
        self.slot_h = slot_h
        self.items = [None] * slots  # None = empty; else item dict from the DB
        self.width = width
        self.name_font = pygame.font.SysFont(None, 22)
        self.meta_font = pygame.font.SysFont(None, 18)
        self._flash_remaining = [0.0] * slots
        self._item_icons = {}

    def slot_rect(self, i):
        return pygame.Rect(
            self.x + i * (self.slot_w + self.gap),
            self.y,
            self.slot_w,
            self.slot_h,
        )

    def place_items(self, items):
        """Fill slots left-to-right; leftover slots stay empty."""
        self.items = [None] * len(self.items)
        self._flash_remaining = [0.0] * len(self.items)
        for i, item in enumerate(items[: len(self.items)]):
            self.items[i] = item

    def item_at_pos(self, pos):
        """Return (item, slot_index) under pos, or (None, None)."""
        for i, item in enumerate(self.items):
            if item is not None and self.slot_rect(i).collidepoint(pos):
                return item, i
        return None, None

    def flash_slot(self, index):
        if 0 <= index < len(self._flash_remaining):
            self._flash_remaining[index] = CLICK_FLASH_SECONDS

    def update(self, dt):
        for i, remaining in enumerate(self._flash_remaining):
            if remaining > 0:
                self._flash_remaining[i] = max(0.0, remaining - dt)

    def draw(self, surface):
        mouse = pygame.mouse.get_pos()
        for i, item in enumerate(self.items):
            rect = self.slot_rect(i)
            hovering = item is not None and rect.collidepoint(mouse)
            flashing = self._flash_remaining[i] > 0
            out_of_stock = item is not None and item.get("stock_quantity", 0) <= 0

            fill = CLICK_FILL if flashing else config.CARD
            pygame.draw.rect(surface, fill, rect, border_radius=6)

            if out_of_stock:
                border, width = OUT_OF_STOCK, 4
            elif hovering or flashing:
                border, width = HOVER_BORDER, 5
            else:
                border, width = config.CARD_BORDER, 3
            pygame.draw.rect(surface, border, rect, width, border_radius=6)

            if item is not None:
                self._draw_item(surface, rect, item)
                stock = int(item.get("stock_quantity", 0))
                stock_color = OUT_OF_STOCK if stock <= 0 else config.TEXT_MUTED
                stock_img = self.meta_font.render(f"Stock: {stock}", True, stock_color)
                surface.blit(
                    stock_img,
                    stock_img.get_rect(midtop=(rect.centerx, rect.bottom + 22)),
                )
        pygame.draw.rect(
            surface,
            config.FLOOR,
            (self.x - 12, self.y + self.slot_h + 6, self.width + 24, 12),
            border_radius=4,
        )

    def _draw_item(self, surface, rect, item):
        name = str(item.get("item_name", "?")).title()
        price = float(item.get("price", 0))
        name_img = self.name_font.render(name, True, config.TEXT)
        price_img = self.meta_font.render(f"${price:.2f}", True, config.ACCENT)

        pad = 8
        icon = self._get_item_icon(item.get("item_name", ""))

        if icon is not None:
            icon_padding = 2
            max_width = rect.width - 2 * icon_padding
            max_height = max(20, int(rect.height * 0.58))
            scale = min(max_width / icon.get_width(), max_height / icon.get_height())
            icon = pygame.transform.smoothscale(
                icon,
                (max(1, int(icon.get_width() * scale)), max(1, int(icon.get_height() * scale))),
            )
            icon_rect = icon.get_rect(midtop=(rect.centerx, rect.top + 4))
            surface.blit(icon, icon_rect)
            y = icon_rect.bottom + 2
        else:
            y = rect.top + pad

        for img in (name_img, price_img):
            clipped = img
            if img.get_width() > rect.width - 2 * pad:
                clipped = img.subsurface((0, 0, rect.width - 2 * pad, img.get_height()))
            surface.blit(clipped, clipped.get_rect(midtop=(rect.centerx, y)))
            y += img.get_height() + 4

    def _get_item_icon(self, item_name):
        normalized = str(item_name).strip().lower()
        filename = ITEM_ICON_FILES.get(normalized)
        if filename is None:
            return None

        if normalized not in self._item_icons:
            icon_path = os.path.join(config.ASSETS_DIR, "icons", filename)
            if not os.path.isfile(icon_path):
                return None
            self._item_icons[normalized] = pygame.image.load(icon_path).convert_alpha()
        return self._item_icons[normalized]
