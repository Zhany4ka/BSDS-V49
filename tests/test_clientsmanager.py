import threading
import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.ClientsManager import ClientsManager


class ClientsManagerTests(unittest.TestCase):
    def setUp(self):
        with ClientsManager._lock:
            ClientsManager.PlayersList.clear()

    def tearDown(self):
        with ClientsManager._lock:
            ClientsManager.PlayersList.clear()

    def test_add_and_count(self):
        self.assertEqual(ClientsManager.GetCount(), 0)
        socket = object()
        ClientsManager.AddPlayer([0, 42], socket)
        self.assertEqual(ClientsManager.GetCount(), 1)
        self.assertIs(ClientsManager.GetAll()[42]["Socket"], socket)

    def test_keyed_by_low_id(self):
        ClientsManager.AddPlayer([1, 42], "first")
        ClientsManager.AddPlayer([2, 43], "second")
        self.assertEqual(sorted(ClientsManager.GetAll()), [42, 43])

    def test_adding_same_player_replaces_socket(self):
        ClientsManager.AddPlayer([0, 42], "first")
        ClientsManager.AddPlayer([0, 42], "second")
        self.assertEqual(ClientsManager.GetCount(), 1)
        self.assertEqual(ClientsManager.GetAll()[42]["Socket"], "second")

    def test_remove_existing_player(self):
        ClientsManager.AddPlayer([0, 42], "socket")
        self.assertTrue(ClientsManager.RemovePlayer([0, 42]))
        self.assertEqual(ClientsManager.GetCount(), 0)

    def test_remove_missing_player_is_safe(self):
        self.assertFalse(ClientsManager.RemovePlayer([0, 42]))
        self.assertEqual(ClientsManager.GetCount(), 0)

    def test_get_all_returns_snapshot(self):
        ClientsManager.AddPlayer([0, 42], "socket")
        snapshot = ClientsManager.GetAll()
        snapshot[42]["Socket"] = "tampered"
        snapshot[99] = {"Socket": "new"}
        self.assertEqual(ClientsManager.GetAll(), {42: {"Socket": "socket"}})
        self.assertEqual(ClientsManager.GetCount(), 1)

    def test_invalid_player_ids_are_rejected(self):
        for playerID in (None, [], [1]):
            with self.subTest(playerID=playerID):
                with self.assertRaises(ValueError):
                    ClientsManager.AddPlayer(playerID, "socket")
                with self.assertRaises(ValueError):
                    ClientsManager.RemovePlayer(playerID)

    def test_concurrent_add_and_remove(self):
        errors = []
        barrier = threading.Barrier(8)

        def worker(offset):
            try:
                barrier.wait()
                for index in range(250):
                    low = offset * 1000 + index
                    ClientsManager.AddPlayer([0, low], f"socket-{low}")
                    ClientsManager.GetAll()
                    if index % 2 == 0:
                        ClientsManager.RemovePlayer([0, low])
                    ClientsManager.GetCount()
            except Exception as error:  # pragma: no cover - failure reporting
                errors.append(error)

        threads = [threading.Thread(target=worker, args=(index,)) for index in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])
        self.assertEqual(ClientsManager.GetCount(), 8 * 125)

    def test_concurrent_conflicting_updates_leave_consistent_entry(self):
        errors = []
        barrier = threading.Barrier(8)

        def worker(socket_name):
            try:
                barrier.wait()
                for _ in range(200):
                    ClientsManager.AddPlayer([0, 7], socket_name)
                    entry = ClientsManager.GetAll().get(7)
                    if entry is not None and entry["Socket"] not in {f"s{i}" for i in range(8)}:
                        raise AssertionError(f"unexpected socket {entry['Socket']}")
            except Exception as error:  # pragma: no cover - failure reporting
                errors.append(error)

        threads = [threading.Thread(target=worker, args=(f"s{i}",)) for i in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])
        self.assertEqual(ClientsManager.GetCount(), 1)


if __name__ == "__main__":
    unittest.main()
