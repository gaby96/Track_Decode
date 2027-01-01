import asyncio

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.auth import get_user_model
from django.test import TransactionTestCase, override_settings
from game_types.models import GameType
from games.models import Game

from .models import Player, Team


@override_settings(CHANNEL_LAYERS={
    "default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}
})
class ReassignmentTests(TransactionTestCase):
    # Restore migration-seeded game types after each database flush.
    serialized_rollback = True

    def setUp(self):
        self.host = get_user_model().objects.create_user(username="host")
        self.client.force_login(self.host)
        self.game = Game.objects.create(
            host=self.host, game_type_id=GameType.WORLD, name="Quiz", number_of_teams=2,
            registration_open=False, status=Game.Status.TEAMS_ASSIGNED,
        )
        self.a, self.b = [
            Team.objects.create(game=self.game, name=str(i), position=i)
            for i in (1, 2)
        ]
        self.one, self.two, self.three = [
            Player.objects.create(game=self.game, team=team, display_name=str(i))
            for i, team in enumerate([self.a, self.a, self.b])
        ]
        self.b.leader = self.three
        self.b.save()

    def change(self, player, source, target, partner=None):
        data = {"source_team_id": source.pk, "team_id": target.pk}
        if partner:
            data["swap_player_id"] = str(partner.pk)
        return self.client.patch(
            f"/api/games/{self.game.pk}/players/{player.pk}/team/",
            data, content_type="application/json",
        ).status_code

    def test_move_updates_leaders_and_notifies_both_clients(self):
        layer = get_channel_layer()
        for channel in ("first", "second"):
            async_to_sync(layer.group_add)(f"game_{self.game.join_token}", channel)
        self.assertEqual(self.change(self.one, self.a, self.b), 204)
        self.a.refresh_from_db()
        self.b.refresh_from_db()
        self.assertEqual(self.a.leader, self.two)
        self.assertIsNone(self.b.leader)
        self.assertTrue(self.b.players.filter(pk=self.one.pk).exists())

        async def receive(channel):
            return await asyncio.wait_for(layer.receive(channel), timeout=1)

        for channel in ("first", "second"):
            event = async_to_sync(receive)(channel)
            self.assertEqual(event["payload"]["type"], "teams.changed")

    def test_empty_team_rejected_but_swap_allowed(self):
        Game.objects.filter(pk=self.game.pk).update(game_type_id=GameType.MUSIC)
        self.assertEqual(self.change(self.three, self.b, self.a), 409)
        self.assertEqual(self.change(self.three, self.b, self.a, self.one), 204)
        self.b.refresh_from_db()
        self.assertEqual(self.b.leader, self.one)
        self.assertEqual(self.b.players.get(), self.one)
        self.assertTrue(self.a.players.filter(pk=self.three.pk).exists())

    def test_stale_move_and_stale_swap_are_rejected(self):
        self.assertEqual(self.change(self.one, self.a, self.b), 204)
        self.assertEqual(self.change(self.one, self.a, self.b), 409)
        self.assertEqual(self.change(self.three, self.b, self.a, self.one), 409)
        self.assertEqual(self.a.players.get(), self.two)

    def test_other_game(self):
        other = Game.objects.create(host=self.host, game_type_id=GameType.MUSIC, name="Other", number_of_teams=2)
        team = Team.objects.create(game=other, name="Other", position=1)
        outsider = Player.objects.create(game=other, team=team, display_name="Other")
        self.assertEqual(self.change(self.one, self.a, team), 409)
        self.assertEqual(self.change(outsider, self.a, self.b), 404)
        self.assertEqual(self.change(self.one, self.a, self.b, outsider), 404)

    def test_host_only(self):
        self.client.force_login(get_user_model().objects.create_user(username="other"))
        self.assertEqual(self.change(self.one, self.a, self.b), 404)
        self.client.logout()
        self.assertIn(self.change(self.one, self.a, self.b), (401, 403))

    def test_locked_stages(self):
        for stage in Game.Status.values:
            if stage != Game.Status.TEAMS_ASSIGNED:
                Game.objects.filter(pk=self.game.pk).update(status=stage)
                self.assertEqual(self.change(self.one, self.a, self.b), 409, stage)

    def remove(self, player):
        url = f"/api/games/{self.game.pk}/players/{player.pk}/"
        return self.client.delete(url, query_params={"source_team_id": str(player.team_id or "")}).status_code

    def test_removal_preserves_teams(self):
        self.assertEqual(self.remove(self.three), 409)
        self.assertEqual(self.remove(self.one), 204)
        self.a.refresh_from_db()
        self.assertEqual(self.a.leader, self.two)
        self.assertEqual(self.a.players.get(), self.two)
        self.assertEqual(self.remove(self.one), 404)

    def test_remove_unassigned_guest(self):
        for stage in (Game.Status.LOBBY_OPEN, Game.Status.LOBBY_CLOSED):
            Game.objects.filter(pk=self.game.pk).update(status=stage)
            guest = Player.objects.create(game=self.game, display_name="Guest")
            self.assertEqual(self.remove(guest), 204)
            self.assertFalse(Player.objects.filter(pk=guest.pk).exists())

    def test_remove_checks_owner_stage_and_team(self):
        self.client.force_login(get_user_model().objects.create_user(username="other"))
        self.assertEqual(self.remove(self.one), 404)
        self.client.force_login(self.host)
        self.assertEqual(self.change(self.one, self.a, self.b), 204)
        self.assertEqual(self.remove(self.one), 409)
        self.one.refresh_from_db()
        for stage in Game.Status.values:
            if stage not in ("LOBBY_OPEN", "LOBBY_CLOSED", "TEAMS_ASSIGNED"):
                Game.objects.filter(pk=self.game.pk).update(status=stage)
                self.assertEqual(self.remove(self.one), 409)
        self.assertTrue(Player.objects.filter(pk=self.one.pk).exists())
