# Owner: Ellie
# One aisle on the store map, labeled with its name.
# Clicking it calls select_aisle(aisle_id) from game_state to open that aisle.

import os

import pygame
import config


class Aisle:
    def __init__(self, aisle_id, name, rect, game_state):
        self.aisle_id = aisle_id
        self.name = name
        fx, fy, fw, fh = rect  # fractions of the window (see data/aisles.py)
        self.rect = pygame.Rect(int(fx * config.WIDTH), int(fy * config.HEIGHT),
                                round(fw * config.WIDTH), round(fh * config.HEIGHT))
        image_path = os.path.join(config.STORE_DIR, "Aisle.png")
        self.image = pygame.image.load(image_path).convert_alpha()
        self.image = pygame.transform.smoothscale(self.image, self.rect.size)
        self.game_state = game_state
        self.font = pygame.font.SysFont(None, config.BODY_SIZE)

    @property
    def focused(self):
        return self.game_state.focused_aisle_id == self.aisle_id

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos) and self.focused:
                self.game_state.select_aisle(self.aisle_id)
                return True
        return False

    def draw(self, surface):
        surface.blit(self.image, self.rect)
        if self.focused:
            self._draw_glow(surface)
            tag = self.font.render(self.name, True, config.TEXT)
            tag_rect = tag.get_rect(midbottom=(self.rect.centerx, self.rect.top - 6))
            pygame.draw.rect(surface, config.CARD, tag_rect.inflate(16, 10))
            pygame.draw.rect(surface, config.OUTLINE, tag_rect.inflate(16, 10), 2)
            surface.blit(tag, tag_rect)

    def _draw_glow(self, surface):
        pad = 14
        glow = pygame.Surface(
            (self.rect.width + pad * 2, self.rect.height + pad * 2),
            pygame.SRCALPHA,
        )
        gold = config.SELECTED
        for inset, width, alpha in ((0, 10, 35), (4, 7, 70), (8, 4, 120)):
            r = glow.get_rect().inflate(-inset * 2, -inset * 2)
            pygame.draw.rect(glow, (*gold, alpha), r, width=width, border_radius=10)
        surface.blit(glow, (self.rect.x - pad, self.rect.y - pad))
