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

def money(amount):
    return f"-${abs(amount):.2f}" if amount < 0 else f"${amount:.2f}"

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
        self.show_day_end = False
        center_x = config.WIDTH // 2
        result_action = (center_x, config.HEIGHT // 2 + 142)
        result_menu = (center_x, config.HEIGHT // 2 + 206)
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
            "Next Order",
            result_action,
            self.state.play_again,
        )
        self.results_continue_button = Button(
            "Continue",
            result_action,
            lambda: setattr(self, "show_day_end", True),
        )
        # CHANGED: moved down so they sit below the day summary numbers
        self.next_day_button = Button(
            "Continue to Next Day",
            (center_x, config.HEIGHT // 2 + 140),
            self._next_day,
        )
        self.day_main_menu_button = Button(
            "Main Menu",
            (center_x, config.HEIGHT // 2 + 210),
            lambda: self.state.change_screen(game_state.MENU),
        )
        self.expired_main_menu_button = Button(
            "Main Menu",
            result_menu,
            lambda: self.state.change_screen(game_state.MENU),
        )

    def handle_event(self, event):
        if self.state.order_finished:
            if self.show_day_end:
                self.next_day_button.handle_event(event)
                self.day_main_menu_button.handle_event(event)
            elif self.state.day_finished:
                self.results_continue_button.handle_event(event)
            else:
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
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                aisle_id = self.state.focused_aisle_id
                if aisle_id is not None:
                    self.state.select_aisle(aisle_id)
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

        if self.state.order_finished:
            overlay = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 170))
            surface.blit(overlay, (0, 0))

            popup_rect = pygame.Rect(0, 0, 520, 500)
            popup_rect.center = (config.WIDTH // 2, config.HEIGHT // 2)
            pygame.draw.rect(surface, config.CARD, popup_rect, border_radius=16)
            pygame.draw.rect(
                surface, config.CARD_BORDER, popup_rect, width=3, border_radius=16
            )
            if self.show_day_end:
                # CHANGED: real day summary instead of "No new orders today"
                self._draw_day_summary(surface, popup_rect)
                action_button = self.next_day_button
            else:
                self._draw_results(surface, popup_rect)
                self._draw_order_result(surface, popup_rect)
                action_button = (self.results_continue_button if self.state.day_finished
                                 else self.play_again_button)
            action_button.draw(surface)
            if self.show_day_end:
                self.day_main_menu_button.draw(surface)
            elif not self.state.day_finished:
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

    def _next_day(self):
        self.state.next_day()
        self.show_day_end = False

    # NEW: the end-of-day summary
    def _draw_day_summary(self, surface, popup):
        s = self.state
        draw_text(surface, f"Day {s.day} Summary", config.HEADING_SIZE,
                  (popup.centerx, popup.top + 46), config.ACCENT)
        draw_text(surface, "No new orders today", 26,
                  (popup.centerx, popup.top + 84), config.TEXT_MUTED)

        rows = [
            ("Orders completed", f"{s.day_orders_completed} / {s.day_orders_finished}"),
            ("Perfect orders", str(s.day_perfect_orders)),
            ("Items picked", str(s.day_items_picked)),
            ("Earned today", money(s.day_earnings)),
        ]
        left, right = popup.left + 40, popup.right - 40
        y = popup.top + 130
        font = pygame.font.Font(None, 32)
        for label, value in rows:
            surface.blit(font.render(label, True, config.TEXT), (left, y - 10))
            image = font.render(value, True, config.TEXT)
            surface.blit(image, image.get_rect(topright=(right, y - 10)))
            y += 38
        pygame.draw.line(surface, config.CARD_BORDER, (left, y), (right, y), 2)
        big = pygame.font.Font(None, 42)
        surface.blit(big.render("Wallet", True, config.ACCENT), (left, y + 12))
        image = big.render(money(s.wallet), True, config.ACCENT)
        surface.blit(image, image.get_rect(topright=(right, y + 12)))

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

    def _draw_results(self, surface, popup):
        """Title + pay breakdown for when the order ends (time's up or checkout)."""
        result = self.state.result_summary()
        if self.state.order_expired:
            title, subtitle = "Time's Up!", "The order timer ran out"
        elif result["complete"]:
            title, subtitle = "Order Complete!", f"Finished in {result['elapsed']:.1f}s"
        else:
            title, subtitle = "Checked Out Early", f"Checked out after {result['elapsed']:.1f}s"
        draw_text(surface, title, config.HEADING_SIZE, (popup.centerx, popup.top + 46), config.ACCENT)
        draw_text(surface, subtitle, 26, (popup.centerx, popup.top + 84), config.TEXT_MUTED)

        wrong = []
        if result["missing_units"]:
            wrong.append(f"{result['missing_units']} missing")
        if result["extra_units"]:
            wrong.append(f"{result['extra_units']} extra")
        penalty_label = "Penalty" + (f" ({', '.join(wrong)})" if wrong else "")
        rows = [
            ("Speed payout", f"${result['payout']:.2f}"),
            ("Accuracy tip", f"${result['tip']:.2f}"),
            (penalty_label, f"-${result['penalty']:.2f}" if result["penalty"] else "$0.00"),
        ]
        left, right = popup.left + 40, popup.right - 40
        y = popup.top + 128
        font = pygame.font.Font(None, 30)
        for label, value in rows:
            surface.blit(font.render(label, True, config.TEXT), (left, y - 10))
            image = font.render(value, True, config.TEXT)
            surface.blit(image, image.get_rect(topright=(right, y - 10)))
            y += 34
        pygame.draw.line(surface, config.CARD_BORDER, (left, y), (right, y), 2)
        big = pygame.font.Font(None, 40)
        surface.blit(big.render("Total", True, config.ACCENT), (left, y + 12))
        image = big.render(money(result['earnings']), True, config.ACCENT)
        surface.blit(image, image.get_rect(topright=(right, y + 12)))

    def _draw_order_result(self, surface, popup_rect):
        result = self.state.validate_cart()
        y = popup_rect.top + 304
        if result["matches"]:
            draw_text(
                surface,
                "Cart matches the order",
                26,
                (popup_rect.centerx, y),
                (52, 118, 62),
            )
            return

        if result["missing"]:
            names = ", ".join(
                f"{m['item_name'].title()} (-{m['shortfall']})"
                for m in result["missing"]
            )
            self._draw_result_line(
                surface, f"Missing: {names}", y, (170, 105, 20), popup_rect
            )
            y += 24

        if result["incorrect"]:
            names = ", ".join(
                f"{i['item_name'].title()} (+{i['extra']})"
                for i in result["incorrect"]
            )
            self._draw_result_line(
                surface,
                f"Incorrect: {names}",
                y,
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