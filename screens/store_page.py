# Owner: Emma, Megan
# The main store screen. Lays out the player's avatar, HUD, and aisles.

import os

import config
import game_state
import pygame
from components.aisle import Aisle
from components.avatar import draw_avatar
from components.button import Button
from components.hud_placeholders import HudPlaceholders
from data.aisles import AISLES
from data.avatars import get_avatar
from screens.base_screen import BaseScreen, draw_text


class StorePage(BaseScreen):
    def __init__(self, state):
        super().__init__(state)
        bg_path = os.path.join(config.STORE_DIR, "Store_Background.png")
        bg_image = pygame.image.load(bg_path).convert()
        self.bg_image = pygame.transform.smoothscale(
            bg_image, (config.WIDTH, config.HEIGHT)
        )
        self.aisles = [
            Aisle(aisle["id"], aisle["name"], aisle["rect"], state)
            for aisle in AISLES
        ]
        self.hud = HudPlaceholders(state)
        self.paused = False
        center_x = config.WIDTH // 2
        self.continue_button = Button(
            "Continue",
            (center_x, config.HEIGHT // 2 + 35),
            lambda: setattr(self, "paused", False),
        )
        self.main_menu_button = Button(
            "Main Menu",
            (center_x, config.HEIGHT // 2 + 115),
            lambda: self.state.change_screen(game_state.MENU),
        )
        self.play_again_button = Button(
            "Play Again",
            (center_x, config.HEIGHT // 2 + 35),
            self.state.play_again,
        )
        self.expired_main_menu_button = Button(
            "Main Menu",
            (center_x, config.HEIGHT // 2 + 115),
            lambda: self.state.change_screen(game_state.MENU),
        )

    def handle_event(self, event):
        if self.state.order_expired:
            self.play_again_button.handle_event(event)
            self.expired_main_menu_button.handle_event(event)
            return

        if not self.paused and self.hud.handle_event(event):
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.paused = not self.paused
            return

        if self.paused:
            self.continue_button.handle_event(event)
            self.main_menu_button.handle_event(event)
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_LEFT:
                self.state.move_player(-1)
                return
            if event.key == pygame.K_RIGHT:
                self.state.move_player(1)
                return

        for aisle in self.aisles:
            if aisle.handle_event(event):
                break

    def draw(self, surface):
        surface.blit(self.bg_image, (0, 0))
        for aisle in self.aisles:
            aisle.draw(surface)
        draw_avatar(
            surface,
            get_avatar(self.state.avatar_id),
            self._avatar_position(),
            size=100,
        )
        self.hud.draw(surface)

        if self.state.order_expired:
            overlay = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 170))
            surface.blit(overlay, (0, 0))

            popup_rect = pygame.Rect(0, 0, 520, 400)
            popup_rect.center = (config.WIDTH // 2, config.HEIGHT // 2)
            pygame.draw.rect(surface, config.CARD, popup_rect, border_radius=16)
            pygame.draw.rect(
                surface, config.CARD_BORDER, popup_rect, width=3, border_radius=16
            )
            draw_text(
                surface,
                "Time's Up!",
                config.HEADING_SIZE,
                (popup_rect.centerx, popup_rect.top + 48),
                config.ACCENT,
            )
            draw_text(
                surface,
                f"You earned ${self.state.earnings:.2f}",
                config.BODY_SIZE,
                (popup_rect.centerx, popup_rect.top + 92),
                config.TEXT,
            )
            self._draw_order_result(surface, popup_rect)
            self.play_again_button.rect.center = (
                popup_rect.centerx, popup_rect.bottom - 108
            )
            self.expired_main_menu_button.rect.center = (
                popup_rect.centerx, popup_rect.bottom - 44
            )
            self.play_again_button.draw(surface)
            self.expired_main_menu_button.draw(surface)
        elif self.paused:
            overlay = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            surface.blit(overlay, (0, 0))
            draw_text(
                surface,
                "Paused",
                config.TITLE_SIZE,
                (config.WIDTH // 2, config.HEIGHT // 2 - 60),
                config.BUTTON_TEXT,
            )
            self.continue_button.draw(surface)
            self.main_menu_button.draw(surface)

    def _focused_aisle(self):
        focused_id = self.state.focused_aisle_id
        for aisle in self.aisles:
            if aisle.aisle_id == focused_id:
                return aisle
        return self.aisles[0] if self.aisles else None

    def _avatar_position(self):
        aisle = self._focused_aisle()
        if aisle is None:
            return (config.WIDTH // 2, config.HEIGHT - 170)
        # Stand at the front (bottom) of the aisle the player is facing.
        return (aisle.rect.centerx, aisle.rect.bottom + 28)

    def _draw_order_result(self, surface, popup_rect):
        result = self.state.validate_cart()
        if result["matches"]:
            draw_text(
                surface,
                "Cart matches the order",
                26,
                (popup_rect.centerx, popup_rect.top + 140),
                (52, 118, 62),
            )
            return

        if result["incorrect"]:
            names = ", ".join(
                f"{i['item_name'].title()} (+{i['extra']})"
                for i in result["incorrect"]
            )
            self._draw_result_line(
                surface,
                f"Incorrect: {names}",
                popup_rect.top + 140,
                (180, 55, 70),
                popup_rect,
            )

    @staticmethod
    def _draw_result_line(surface, text, y, color, popup_rect):
        font = pygame.font.Font(None, 24)
        image = font.render(text, True, color)
        max_width = popup_rect.width - 40
        if image.get_width() > max_width > 0:
            image = image.subsurface((0, 0, max_width, image.get_height()))
        surface.blit(image, image.get_rect(center=(popup_rect.centerx, y)))
