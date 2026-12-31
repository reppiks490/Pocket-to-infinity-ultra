import importlib.metadata as md, pyspiel
g = pyspiel.load_game("tic_tac_toe")
s = g.new_initial_state()
acts = s.legal_actions()
assert acts, "no legal actions"
s.apply_action(acts[0])
print("PASS open-spiel", md.version("open-spiel"), "tic_tac_toe legal", acts, "after move player", s.current_player())
print("QUALIFICATION: full offline game load/state transition on tic_tac_toe")
