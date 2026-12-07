import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

import config
import game_state
from game_state import GameState
from screens.store_page import StorePage


def _click(pos):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": pos})


def _key(key):
    return pygame.event.Event(pygame.KEYDOWN, {"key": key})


class StorePlayerMovementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((config.WIDTH, config.HEIGHT))

    def setUp(self):
        self.state = GameState()
        self.state.change_screen(game_state.STORE)
        self.store = StorePage(self.state)

    def test_avatar_stands_in_front_of_the_focused_aisle(self):
        aisle = self.store._focused_aisle()
        self.assertIsNotNone(aisle)
        x, y = self.store._avatar_position()
        self.assertEqual(x, aisle.rect.centerx)
        self.assertGreaterEqual(y, aisle.rect.bottom)

        self.state.move_player(1)
        moved = self.store._focused_aisle()
        self.assertNotEqual(moved.aisle_id, aisle.aisle_id)
        x, y = self.store._avatar_position()
        self.assertEqual(x, moved.rect.centerx)

    def test_right_and_left_keys_walk_between_aisles(self):
        order = self.state.aisle_order()
        self.store.handle_event(_key(pygame.K_RIGHT))
        self.assertEqual(self.state.focused_aisle_id, order[1])
        self.store.handle_event(_key(pygame.K_LEFT))
        self.assertEqual(self.state.focused_aisle_id, order[0])

    def test_only_the_aisle_in_front_of_the_player_can_be_clicked(self):
        focused = self.store._focused_aisle()
        other = next(aisle for aisle in self.store.aisles if aisle.aisle_id != focused.aisle_id)

        self.store.handle_event(_click(other.rect.center))
        self.assertEqual(self.state.screen, game_state.STORE)

        self.store.handle_event(_click(focused.rect.center))
        self.assertEqual(self.state.screen, game_state.AISLE)
        self.assertEqual(self.state.current_aisle_id, focused.aisle_id)

    def test_focused_aisle_is_marked_for_glow(self):
        focused = self.store._focused_aisle()
        self.assertTrue(focused.focused)
        for aisle in self.store.aisles:
            if aisle is not focused:
                self.assertFalse(aisle.focused)

    def test_enter_key_opens_the_focused_aisle(self):
        self.store.handle_event(_key(pygame.K_RIGHT))
        target = self.state.focused_aisle_id
        self.store.handle_event(_key(pygame.K_RETURN))
        self.assertEqual(self.state.screen, game_state.AISLE)
        self.assertEqual(self.state.current_aisle_id, target)


if __name__ == "__main__":
    unittest.main()
