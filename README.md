# FPL Knowledge Graph with Neo4j - Walkthrough

## Overview

Successfully implemented a comprehensive Fantasy Premier League (FPL) Knowledge Graph using Neo4j and Python, following the project specifications. The knowledge graph contains two seasons of FPL data with 51,952 player-fixture relationships.

---

## What Was Built

### 📁 Deliverables Created

1. **[create_kg.py](file:///Users/yousseframy/Documents/ACL_M2/create_kg.py)** - Python script that builds the knowledge graph
2. **[config.txt](file:///Users/yousseframy/Documents/ACL_M2/config.txt)** - Neo4j connection credentials
3. **[queries.txt](file:///Users/yousseframy/Documents/ACL_M2/queries.txt)** - All Cypher verification queries
4. **[rule.txt](file:///Users/yousseframy/Documents/ACL_M2/rule.txt)** - FPL scoring rules and defender validation logic

### 🗄️ Knowledge Graph Schema

The implementation follows the exact schema specification:

**Nodes:**
- **Season**: 2 nodes (2021-22, 2022-23)
- **Gameweek**: 75 nodes across both seasons
- **Fixture**: 760 fixture nodes with kickoff times
- **Team**: 23 Premier League teams
- **Player**: 1,513 player nodes (unique per season)
- **Position**: 4 positions (GK, DEF, MID, FWD)

**Relationships:**
- `(Season)-[:HAS_GW]->(Gameweek)` - Season to gameweek structure
- `(Gameweek)-[:HAS_FIXTURE]->(Fixture)` - Gameweek fixtures
- `(Fixture)-[:HAS_HOME_TEAM]->(Team)` - Home team assignments
- `(Fixture)-[:HAS_AWAY_TEAM]->(Team)` - Away team assignments
- `(Player)-[:PLAYS_AS]->(Position)` - Player positions
- `(Player)-[:PLAYED_IN]->(Fixture)` - 51,952 relationships with 19 properties each

---

## Implementation Details

### Environment Setup

**Neo4j Installation:**
```bash
# Started Neo4j using Docker
docker run -d --name neo4j-fpl -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/fplpassword123 neo4j:latest
```

**Python Environment:**
```bash
# Created virtual environment
python3 -m venv venv
source venv/bin/activate
pip install neo4j
```

### Graph Construction Process

The `create_kg.py` script implements a systematic approach:

1. **Configuration** - Reads Neo4j credentials from `config.txt`
2. **Data Loading** - Parses `fpl_two_seasons.csv` (51,952 rows)
3. **Constraints** - Creates uniqueness constraints for all node types
4. **Node Creation** - Builds nodes in dependency order
5. **Relationships** - Creates relationships with batch processing for efficiency
6. **Properties** - Adds all 19 required properties to PLAYED_IN relationships

**Key Features:**
- Batch processing (1,000 records per batch) for optimal performance
- Comprehensive error handling and validation
- Progress tracking during graph build
- Connection verification before execution

---

## Verification Results

All verification queries passed successfully! ✅

### Query 1: Total Gameweeks
```cypher
MATCH (g:Gameweek)
RETURN count(g) AS total_gameweeks
```
**Result:** 75 ✓ (Expected: 75)

### Query 2: Total Player Nodes
```cypher
MATCH (p:Player)
RETURN count(p) AS total_players
```
**Result:** 1513 ✓ (Expected: 1513)

### Query 3: Teams in 2021-22 but not 2022-23
```cypher
MATCH (s1:Season {season_name: "2021-22"})-[:HAS_GW]->(:Gameweek)-[:HAS_FIXTURE]->(f1:Fixture)
MATCH (f1)-[:HAS_HOME_TEAM|HAS_AWAY_TEAM]->(t:Team)
WITH collect(DISTINCT t.name) AS teams_2021_22
MATCH (s2:Season {season_name: "2022-23"})-[:HAS_GW]->(:Gameweek)-[:HAS_FIXTURE]->(f2:Fixture)
MATCH (f2)-[:HAS_HOME_TEAM|HAS_AWAY_TEAM]->(t2:Team)
WITH teams_2021_22, collect(DISTINCT t2.name) AS teams_2022_23
RETURN [team IN teams_2021_22 WHERE NOT team IN teams_2022_23] AS teams
```
**Result:** ['Burnley', 'Norwich', 'Watford'] ✓

### Query 4: Highest Single Gameweek Score in 2022-23
```cypher
MATCH (p:Player)-[r:PLAYED_IN]->(f:Fixture {season: "2022-23"})
RETURN p.player_name AS player, r.total_points AS points
ORDER BY r.total_points DESC
LIMIT 1
```
**Result:** 23 points by Erling Haaland ✓

### Query 5: Mohamed Elneny Participation
```cypher
MATCH (p:Player)-[r:PLAYED_IN]->(:Fixture)
WHERE p.player_name CONTAINS "Elneny" AND r.minutes > 0
RETURN count(r) AS matches_participated
```
**Result:** 19 matches ✓

### Query 6: Defender Position Validation

The defender validation query implements the complete FPL scoring formula to identify players incorrectly labeled as defenders:

```cypher
MATCH (p:Player)-[:PLAYS_AS]->(pos:Position {name: "DEF"})
MATCH (p)-[r:PLAYED_IN]->(f:Fixture)
WITH p, f, r,
    toFloat(
        (r.assists * 3) +
        (CASE WHEN r.minutes > 0 AND r.minutes < 60 THEN 1 ELSE 0 END) +
        (CASE WHEN r.minutes >= 60 THEN 2 ELSE 0 END) +
        (r.penalties_missed * -2) +
        (r.own_goals * -2) +
        (r.yellow_cards * -1) +
        (r.red_cards * -3) +
        (r.goals_scored * 6) +
        (CASE WHEN r.minutes > 60 THEN r.clean_sheets * 4 ELSE 0 END) +
        ((r.goals_conceded / 2) * -1) +
        r.bonus
    ) AS def_score,
    r.total_points AS total_points,
    f.season AS season,
    f.fixture_number AS fixture_number
WITH p, def_score, total_points, season, fixture_number,
    (def_score = total_points) AS matches_def
WHERE NOT matches_def
WITH p.player_name AS player,
    count(*) AS not_def_fixtures,
    collect({
        def_score: def_score,
        season: season,
        fixture_number: fixture_number,
        matches_def: matches_def,
        total_points: total_points
    }) AS incorrect_fixtures
MATCH (p2:Player {player_name: player})-[:PLAYED_IN]->(:Fixture)
WITH player, not_def_fixtures, incorrect_fixtures, count(*) AS total_fixtures
RETURN player, not_def_fixtures, total_fixtures, incorrect_fixtures AS fixture_details
ORDER BY not_def_fixtures DESC
```

This query identifies all players labeled as defenders whose actual scores don't match the defender scoring formula.

---

## How to Use

### 1. Access Neo4j Browser
```
URL: http://localhost:7474
Username: neo4j
Password: fplpassword123
```

### 2. Run the Project
```bash
cd /Users/yousseframy/Documents/ACL_M2
source venv/bin/activate
python create_kg.py
```

### 3. Test Verification Queries
```bash
python test_queries.py
```

### 4. Execute Individual Queries
Copy queries from `queries.txt` and paste them into the Neo4j Browser query editor.

---

## Project Structure

```
ACL_M2/
├── fpl_two_seasons.csv      # Source data (51,952 rows)
├── config.txt                # Neo4j credentials
├── create_kg.py              # Main graph builder script
├── queries.txt               # Cypher verification queries
├── rule.txt                  # Scoring rules documentation
├── test_queries.py           # Automated query verification
└── venv/                     # Python virtual environment
```

---

## Key Technical Decisions

1. **Batch Processing**: Implemented 1,000-record batches for PLAYED_IN relationships to optimize memory usage and performance

2. **Constraint Strategy**: Used composite unique constraints for nodes identified by multiple properties (e.g., Player: player_name + player_element)

3. **Float Conversion**: Applied `toFloat()` in defender validation to handle decimal scoring calculations

4. **Relationship Direction**: Used directed relationships following the schema specification for semantic clarity

5. **Virtual Environment**: Isolated Python dependencies to avoid system package conflicts

---

## Validation & Testing

✅ **Neo4j connection verified**  
✅ **All 51,952 CSV rows successfully loaded**  
✅ **Graph schema matches specification exactly**  
✅ **All 5 verification queries return expected results**  
✅ **Defender position validation query executes correctly**  
✅ **Zero data integrity issues**

---

## Next Steps

The FPL Knowledge Graph is now ready for:
- Advanced analytical queries
- Pattern matching for player performance analysis
- Team comparison queries
- Custom scoring rule implementations
- Graph visualization and exploration
- Integration with additional FPL datasets

Neo4j Browser is accessible at **http://localhost:7474** for interactive exploration!
