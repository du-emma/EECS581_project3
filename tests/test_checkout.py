# Tests for early checkout: scoring, the checkout button/dialog, and HUD layout.
# Run from the project root:  python -m unittest discover -s tests -t . -v

import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

import config
import game_state
from components.checkout import Checkout
from components.hud_placeholders import HudPlaceholders
from game_state import GameState

MILK = {"item_id": 1, "item_name": "milk"}
EGGS = {"item_id": 2, "item_name": "eggs"}
APPLES = {"item_id": 3, "item_name": "apples"}
CANDY = {"item_id": 99, "item_name": "candy"}
PRODUCTS = [MILK, EGGS, APPLES]


def _click(pos):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": pos})


def _key(key):
    return pygame.event.Event(pygame.KEYDOWN, {"key": key})


class CheckoutTestCase(unittest.TestCase):
    def setUp(self):
        for target, value in (("_restock", None), ("_available_items", PRODUCTS)):
            p = patch.object(GameState, target, return_value=value)
            p.start()
            self.addCleanup(p.stop)
        self.state = GameState()
        self.state.start_game()
        self.state.change_screen(game_state.AISLE)

    def order(self, *pairs):
        self.state.set_order(list(pairs))

    def fill(self, *pairs):
        for product, qty in pairs:
            for _ in range(qty):
                self.state.add_to_cart(product)


class TestCheckoutScoring(CheckoutTestCase):
    def test_complete_order_pays_speed_tier_plus_tip(self):
        self.order((MILK, 2), (EGGS, 1))
        self.fill((MILK, 2), (EGGS, 1))
        self.state.update(8)
        self.assertEqual(self.state.checkout(), 65)      # 60 speed + 5 tip
        self.assertEqual(self.state.earnings, 65)

    def test_faster_checkout_earns_more(self):
        results = {}
        for seconds in (5, 15, 25, 35, 45):
            self.state.start_game()
            self.order((MILK, 1))
            self.fill((MILK, 1))
            self.state.update(seconds)
            results[seconds] = self.state.checkout()
        self.assertEqual(results, {5: 65, 15: 55, 25: 45, 35: 35, 45: 25})

    def test_incomplete_order_gets_no_speed_bonus_and_is_penalized(self):
        self.order((MILK, 2), (EGGS, 1))
        self.fill((MILK, 1))                              # 2 units short
        self.state.update(3)                              # very fast, but incomplete
        self.assertEqual(self.state.checkout(), 10)       # 20 base - 2*5
        summary = self.state.result_summary()
        self.assertEqual((summary["payout"], summary["tip"], summary["penalty"]), (20, 0, 10))
        self.assertEqual(summary["missing_units"], 2)
        self.assertFalse(summary["complete"])

    def test_empty_cart_is_never_better_than_waiting_out_the_timer(self):
        self.order((MILK, 1), (EGGS, 1), (APPLES, 1))
        self.state.update(1)
        early = self.state.checkout()
        self.state.start_game()
        self.order((MILK, 1), (EGGS, 1), (APPLES, 1))
        self.state.update(60)
        self.assertEqual(early, self.state.earnings)

    def test_extra_items_are_penalized(self):
        self.order((MILK, 1))
        self.fill((MILK, 1), (CANDY, 2))
        self.state.update(5)
        self.assertEqual(self.state.checkout(), 50)       # 60 speed + 0 tip - 2*5
        self.assertEqual(self.state.result_summary()["extra_units"], 2)

    def test_earnings_never_negative(self):
        self.order((MILK, 3), (EGGS, 3), (APPLES, 3))
        self.assertEqual(self.state.checkout(), 0)

    def test_checkout_freezes_timer_and_shows_results_on_store(self):
        self.order((MILK, 1))
        self.fill((MILK, 1))
        self.state.toggle_cart()
        self.state.update(12)
        self.state.checkout()
        self.assertEqual(self.state.screen, game_state.STORE)
        self.assertTrue(self.state.order_checked_out)
        self.assertTrue(self.state.order_finished)
        self.assertFalse(self.state.order_expired)
        self.assertFalse(self.state.cart_open)
        self.state.update(30)
        self.assertEqual(self.state.elapsed, 12)

    def test_results_stay_frozen_after_checkout(self):
        self.order((MILK, 1))
        self.fill((MILK, 1))
        self.state.update(5)
        self.state.checkout()
        before = dict(self.state.result_summary())
        self.state.add_to_cart(CANDY)
        self.assertEqual(self.state.result_summary(), before)
        self.assertEqual(self.state.earnings, 65)

    def test_checkout_is_a_noop_when_unavailable(self):
        fresh = GameState()
        self.assertFalse(fresh.can_checkout)
        self.assertIsNone(fresh.checkout())               # not started

        self.order((MILK, 1))
        self.fill((MILK, 1))
        self.state.update(60)                             # expired -> settled
        self.assertFalse(self.state.can_checkout)
        self.assertIsNone(self.state.checkout())
        self.assertFalse(self.state.order_checked_out)

        self.state.start_game()
        self.order((MILK, 1))
        self.fill((MILK, 1))
        first = self.state.checkout()
        self.state.update(0)
        self.assertIsNone(self.state.checkout())          # second click does nothing
        self.assertEqual(self.state.earnings, first)

    def test_play_again_after_checkout_starts_fresh(self):
        self.order((MILK, 1))
        self.state.checkout()
        self.state.play_again()
        self.assertFalse(self.state.order_checked_out)
        self.assertFalse(self.state.order_finished)
        self.assertTrue(self.state.can_checkout)
        self.assertEqual(self.state.elapsed, 0)


class TestCheckoutUI(CheckoutTestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((config.WIDTH, config.HEIGHT))

    def setUp(self):
        super().setUp()
        self.icon = pygame.Rect(884, 32, 70, 70)
        self.checkout = Checkout(self.state, self.icon)

    def test_button_sits_just_left_of_the_cart_icon(self):
        self.assertLess(self.checkout.rect.right, self.icon.left)
        self.assertEqual(self.checkout.rect.centery, self.icon.centery)

    def test_complete_order_checks_out_immediately(self):
        self.order((MILK, 1))
        self.fill((MILK, 1))
        self.assertTrue(self.checkout.handle_event(_click(self.checkout.rect.center)))
        self.assertFalse(self.checkout.confirming)
        self.assertTrue(self.state.order_checked_out)

    def test_incomplete_order_asks_first_then_cancel_keeps_shopping(self):
        self.order((MILK, 2))
        self.fill((MILK, 1))
        self.checkout.handle_event(_click(self.checkout.rect.center))
        self.assertTrue(self.checkout.confirming)
        self.assertFalse(self.state.order_finished)
        self.checkout.handle_event(_click(self.checkout.cancel_button.rect.center))
        self.assertFalse(self.checkout.confirming)
        self.assertTrue(self.state.can_checkout)

    def test_confirm_checks_out_with_penalty(self):
        self.order((MILK, 2))
        self.fill((MILK, 1))
        self.checkout.handle_event(_click(self.checkout.rect.center))
        self.checkout.handle_event(_click(self.checkout.confirm_button.rect.center))
        self.assertTrue(self.state.order_checked_out)
        self.assertEqual(self.state.earnings, 15)         # 20 - 5

    def test_escape_cancels_and_dialog_blocks_other_clicks(self):
        self.order((MILK, 2))
        self.checkout.handle_event(_click(self.checkout.rect.center))
        self.assertTrue(self.checkout.handle_event(_click((5, 700))))   # swallowed
        self.assertFalse(self.state.order_finished)
        self.assertTrue(self.checkout.handle_event(_key(pygame.K_ESCAPE)))
        self.assertFalse(self.checkout.confirming)

    def test_button_ignored_when_checkout_not_possible(self):
        fresh = GameState()
        checkout = Checkout(fresh, self.icon)
        self.assertFalse(checkout.handle_event(_click(checkout.rect.center)))
        self.assertFalse(checkout.confirming)

    def test_dialog_closes_if_timer_runs_out_meanwhile(self):
        self.order((MILK, 2))
        self.checkout.handle_event(_click(self.checkout.rect.center))
        self.state.update(60)
        self.assertFalse(self.checkout.handle_event(_click((5, 5))))
        self.assertFalse(self.checkout.confirming)

    def test_draws_in_every_state(self):
        surface = pygame.Surface((config.WIDTH, config.HEIGHT))
        self.order((MILK, 2))
        self.checkout.draw(surface)                       # idle
        self.fill((MILK, 2))
        self.checkout.draw(surface)                       # ready (order complete)
        self.state.remove_from_cart(MILK["item_id"])
        self.checkout.request_checkout()
        self.checkout.draw(surface)                       # confirming
        self.checkout.confirm_button.on_click()
        self.checkout.draw(surface)                       # disabled after checkout


class TestHudLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((config.WIDTH, config.HEIGHT))

    def test_timer_is_compact_and_nothing_overlaps(self):
        hud = HudPlaceholders(GameState(), show_clipboard=False)
        # The first aisle's hover label starts at about y=126, so the timer must end above it.
        self.assertLessEqual(hud.timer_rect.bottom, 100)
        rects = [hud.timer_rect, hud.checkout.rect, hud.cart.icon_rect, hud.earnings_rect]
        for i, a in enumerate(rects):
            for b in rects[i + 1:]:
                self.assertFalse(a.colliderect(b), (a, b))

    def test_hud_routes_events_to_checkout_before_cart(self):
        state = GameState()
        with patch.object(GameState, "_restock"), patch.object(GameState, "_available_items", return_value=PRODUCTS):
            state.start_game()
        state.set_order([(MILK, 1)])
        state.add_to_cart(MILK)
        hud = HudPlaceholders(state, show_clipboard=False)
        self.assertTrue(hud.handle_event(_click(hud.checkout.rect.center)))
        self.assertTrue(state.order_checked_out)


if __name__ == "__main__":
    unittest.main()