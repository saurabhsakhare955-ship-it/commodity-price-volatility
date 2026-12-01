"""Quick automated check that add / view / update / delete work."""
import app
rid = app.add_record("2026-11-01", "Pune", "onion", "Medium", 9000, 30.5)
assert len(app.view_records("Pune", "Onion")) > 0
app.update_record(rid, price_per_kg=31.0)
assert float(app.view_records("Pune", "Onion").query("id==@rid")["price_per_kg"].iloc[0]) == 31.0
assert app.delete_record(rid) == 1
try: app.add_record("2026-11-01", "Pune", "Onion", "Gold", 1, 1); raise SystemExit("validation failed")
except ValueError: pass
print("CRUD tests passed.")
