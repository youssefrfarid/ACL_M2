# Node Definitions Reference Guide

This document maps the schema from the PDF to the actual implementation in `create_kg.py`.

## Schema from PDF

![Schema from PDF](/Users/yousseframy/.gemini/antigravity/brain/160eaead-60d8-4bd4-8503-e8d368a4efe8/uploaded_image_1764609655757.png)

---

## Node Implementations in create_kg.py

### 1. **Position** Node: `[name]`

**Defined at:** Lines 89-98 in `create_positions()`

```python
def create_positions(self):
    """Create Position nodes"""
    with self.driver.session() as session:
        positions = ['GK', 'DEF', 'MID', 'FWD']
        for pos in positions:
            session.run(
                "MERGE (p:Position {name: $name})",
                name=pos
            )
```

**Unique Identifier:** `name`  
**Values:** GK, DEF, MID, FWD

---

### 2. **Season** Node: `[season_name]`

**Defined at:** Lines 100-109 in `create_seasons()`

```python
def create_seasons(self, data):
    """Create Season nodes"""
    with self.driver.session() as session:
        seasons = set(row['season'] for row in data)
        for season in seasons:
            session.run(
                "MERGE (s:Season {season_name: $season_name})",
                season_name=season
            )
```

**Unique Identifier:** `season_name`  
**Example Values:** "2021-22", "2022-23"

---

### 3. **Team** Node: `[name]`

**Defined at:** Lines 111-124 in `create_teams()`

```python
def create_teams(self, data):
    """Create Team nodes"""
    with self.driver.session() as session:
        teams = set()
        for row in data:
            teams.add(row['home_team'])
            teams.add(row['away_team'])
        
        for team in teams:
            session.run(
                "MERGE (t:Team {name: $name})",
                name=team
            )
```

**Unique Identifier:** `name`  
**Example Values:** "Arsenal", "Chelsea", "Liverpool", etc.

---

### 4. **Gameweek** Node: `[season, GW_number]`

**Defined at:** Lines 126-140 in `create_gameweeks()`

```python
def create_gameweeks(self, data):
    """Create Gameweek nodes and HAS_GW relationships"""
    with self.driver.session() as session:
        gameweeks = set((row['season'], int(row['GW'])) for row in data)
        
        for season, gw_num in gameweeks:
            session.run("""
                MATCH (s:Season {season_name: $season})
                MERGE (g:Gameweek {season: $season, GW_number: $gw_num})
                MERGE (s)-[:HAS_GW]->(g)
                """,
                season=season,
                gw_num=gw_num
            )
```

**Unique Identifier:** Composite key of `(season, GW_number)`  
**Properties:**
- `season` - The season this gameweek belongs to
- `GW_number` - Gameweek number (1-38)

---

### 5. **Fixture** Node: `[season, fixture_number], kickoff_time`

**Defined at:** Lines 142-171 in `create_fixtures()`

```python
def create_fixtures(self, data):
    """Create Fixture nodes and relationships"""
    with self.driver.session() as session:
        fixtures = {}
        for row in data:
            fixture_key = (row['season'], int(row['fixture']))
            if fixture_key not in fixtures:
                fixtures[fixture_key] = {
                    'season': row['season'],
                    'fixture_number': int(row['fixture']),
                    'kickoff_time': row['kickoff_time'],
                    'gw_number': int(row['GW']),
                    'home_team': row['home_team'],
                    'away_team': row['away_team']
                }
        
        for fixture_data in fixtures.values():
            session.run("""
                MATCH (g:Gameweek {season: $season, GW_number: $gw_number})
                MATCH (home:Team {name: $home_team})
                MATCH (away:Team {name: $away_team})
                MERGE (f:Fixture {season: $season, fixture_number: $fixture_number})
                SET f.kickoff_time = $kickoff_time
                MERGE (g)-[:HAS_FIXTURE]->(f)
                MERGE (f)-[:HAS_HOME_TEAM]->(home)
                MERGE (f)-[:HAS_AWAY_TEAM]->(away)
                """,
                **fixture_data
            )
```

**Unique Identifier:** Composite key of `(season, fixture_number)`  
**Properties:**
- `season` - The season this fixture belongs to
- `fixture_number` - Unique fixture ID
- `kickoff_time` - Match kickoff timestamp

---

### 6. **Player** Node: `[player_name, player_element]`

**Defined at:** Lines 173-194 in `create_players()`

```python
def create_players(self, data):
    """Create Player nodes and PLAYS_AS relationships"""
    with self.driver.session() as session:
        players = {}
        for row in data:
            player_key = (row['name'], int(row['element']))
            if player_key not in players:
                players[player_key] = {
                    'player_name': row['name'],
                    'player_element': int(row['element']),
                    'position': row['position']
                }
        
        for player_data in players.values():
            session.run("""
                MATCH (pos:Position {name: $position})
                MERGE (p:Player {player_name: $player_name, player_element: $player_element})
                MERGE (p)-[:PLAYS_AS]->(pos)
                """,
                **player_data
            )
```

**Unique Identifier:** Composite key of `(player_name, player_element)`  
**Properties:**
- `player_name` - Player's name
- `player_element` - FPL element ID (allows same player in different seasons)

---

## Constraints Definition

All unique identifiers are enforced through constraints at **Lines 72-79** in `create_constraints()`:

```python
constraints = [
    "CREATE CONSTRAINT season_name IF NOT EXISTS FOR (s:Season) REQUIRE s.season_name IS UNIQUE",
    "CREATE CONSTRAINT gameweek_id IF NOT EXISTS FOR (g:Gameweek) REQUIRE (g.season, g.GW_number) IS UNIQUE",
    "CREATE CONSTRAINT fixture_id IF NOT EXISTS FOR (f:Fixture) REQUIRE (f.season, f.fixture_number) IS UNIQUE",
    "CREATE CONSTRAINT team_name IF NOT EXISTS FOR (t:Team) REQUIRE t.name IS UNIQUE",
    "CREATE CONSTRAINT player_id IF NOT EXISTS FOR (p:Player) REQUIRE (p.player_name, p.player_element) IS UNIQUE",
    "CREATE CONSTRAINT position_name IF NOT EXISTS FOR (pos:Position) REQUIRE pos.name IS UNIQUE",
]
```

---

## Quick Reference Table

| Node Type | Unique Identifiers | Additional Properties | Code Lines |
|-----------|-------------------|----------------------|------------|
| **Season** | `season_name` | None | 100-109 |
| **Gameweek** | `season`, `GW_number` | None | 126-140 |
| **Fixture** | `season`, `fixture_number` | `kickoff_time` | 142-171 |
| **Team** | `name` | None | 111-124 |
| **Player** | `player_name`, `player_element` | None | 173-194 |
| **Position** | `name` | None | 89-98 |

---

## Relationship Properties

The **PLAYED_IN** relationship (Player → Fixture) has 19 properties defined at **Lines 205-229**:

```python
played_in_data = {
    'minutes': int(row['minutes']),
    'goals_scored': int(row['goals_scored']),
    'assists': int(row['assists']),
    'total_points': int(row['total_points']),
    'bonus': int(row['bonus']),
    'clean_sheets': int(row['clean_sheets']),
    'goals_conceded': int(row['goals_conceded']),
    'own_goals': int(row['own_goals']),
    'penalties_saved': int(row['penalties_saved']),
    'penalties_missed': int(row['penalties_missed']),
    'yellow_cards': int(row['yellow_cards']),
    'red_cards': int(row['red_cards']),
    'saves': int(row['saves']),
    'bps': int(row['bps']),
    'influence': float(row['influence']),
    'creativity': float(row['creativity']),
    'threat': float(row['threat']),
    'ict_index': float(row['ict_index']),
    'form': float(row['form']),
}
```

These properties are set at **Lines 253-271** in the `_execute_played_in_batch()` method.
