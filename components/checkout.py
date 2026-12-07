# Checkout button (sits just left of the cart icon) + a confirmation dialog.
#
# Clicking Checkout ends the order early:
#   * complete order  -> checks out immediately (earns the speed tier for the
#     time used, plus the accuracy tip)
#   * incomplete order -> asks first, showing what is missing and the pay the
#     player would get after the $5-per-item penalty
# GameState.checkout() does the actual settling; this file is only UI.

import pygame

import config
from components.button import Button
from screens.base_screen import draw_text

BUTTON_SIZE = (100, 70)
BUTTON_GAP = 12
DIALOG_SIZE = (480, 270)


def _plural(count, word):
    return f"{count} {word}{'' if count == 1 else 's'}"


class Checkout:
    def __init__(self, state, cart_icon_rect):
        self.state = state
        self.rect = pygame.Rect(0, 0, *BUTTON_SIZE)
        self.rect.midright = (cart_icon_rect.left - BUTTON_GAP, cart_icon_rect.centery)

        self.confirming = False
        self.dialog_rect = pygame.Rect(0, 0, *DIALOG_SIZE)
        self.dialog_rect.center = (config.WIDTH // 2, config.HEIGHT // 2)
        self.confirm_button = Button(
            "Check Out",
            (self.dialog_rect.centerx - 110, self.dialog_rect.bottom - 48),
            self._confirm,
            size=(200, 50),
        )
        self.cancel_button = Button(
            "Keep Shopping",
            (self.dialog_rect.centerx + 110, self.dialog_rect.bottom - 48),
            self._cancel,
            size=(200, 50),
        )

    # ----- actions -----

    def request_checkout(self):
        if not self.state.can_checkout:
            return
        if self.state.order_complete:
            self.state.checkout()
        else:
            self.state.close_cart()
            self.confirming = True

    def _confirm(self):
        self.confirming = False
        self.state.checkout()

    def _cancel(self):
        self.confirming = False

    # ----- events / drawing -----

    def handle_event(self, event):
        """Returns True when the event was used (so screens ignore it)."""
        if self.confirming and not self.state.can_checkout:
            self.confirming = False  # order ended (e.g. timer) while asking

        if self.confirming:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self._cancel()
                return True
            if event.type == pygame.MOUSEBUTTONDOWN:
                self.confirm_button.handle_event(event)
                if self.confirming:
                    self.cancel_button.handle_event(event)
                return True
            return event.type == pygame.MOUSEWHEEL

        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.state.can_checkout
            and self.rect.collidepoint(event.pos)
        ):
            self.request_checkout()
            return True
        return False

    def draw(self, surface):
        self._draw_button(surface)
        if self.confirming and self.state.can_checkout:
            self._draw_dialog(surface)

    def _draw_button(self, surface):
        enabled = self.state.can_checkout
        ready = enabled and self.state.order_complete
        hovering = enabled and self.rect.collidepoint(pygame.mouse.get_pos())

        fill = config.SELECTED if ready else config.CARD
        border = config.OUTLINE if hovering or ready else config.CARD_BORDER
        color = config.TEXT if enabled else config.TEXT_MUTED
        pygame.draw.rect(surface, fill, self.rect, border_radius=12)
        pygame.draw.rect(surface, border, self.rect, width=2, border_radius=12)

        cx, cy = self.rect.centerx, self.rect.top + 24
        pygame.draw.lines(
            surface, color, False,
            [(cx - 10, cy), (cx - 3, cy + 8), (cx + 11, cy - 9)], 4,
        )
        draw_text(surface, "Checkout", 24, (self.rect.centerx, self.rect.bottom - 18), color)

    def _draw_dialog(self, surface):
        overlay = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        surface.blit(overlay, (0, 0))

        rect = self.dialog_rect
        pygame.draw.rect(surface, config.CARD, rect, border_radius=16)
        pygame.draw.rect(surface, config.CARD_BORDER, rect, width=3, border_radius=16)
        draw_text(surface, "Check out now?", 44, (rect.centerx, rect.top + 40), config.ACCENT)

        state = self.state
        lines = []
        if state.missing_units:
            lines.append(f"Missing {_plural(state.missing_units, 'item')}")
        if state.extra_units:
            lines.append(f"{_plural(state.extra_units, 'extra item')} in your cart")
        lines.append("Each wrong item costs $5.")
        y = rect.top + 88
        for i, line in enumerate(lines):
            color = config.TEXT_MUTED if i == len(lines) - 1 else config.TEXT
            draw_text(surface, line, 28, (rect.centerx, y), color)
            y += 30
        draw_text(
            surface,
            f"You would {'lose' if state.earnings < 0 else 'earn'} ${abs(state.earnings):.2f}",
            32,
            (rect.centerx, rect.bottom - 100),
            config.ACCENT,
        )
        self.confirm_button.draw(surface)
        self.cancel_button.draw(surface)