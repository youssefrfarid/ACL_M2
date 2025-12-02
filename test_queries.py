#!/usr/bin/env python3
"""
Test verification queries against the Neo4j knowledge graph
"""

from neo4j import GraphDatabase

def read_config(config_file='config.txt'):
    """Read Neo4j configuration"""
    config = {}
    with open(config_file, 'r') as f:
        for line in f:
            line = line.strip()
            if '=' in line and not line.startswith('#'):
                key, value = line.split('=', 1)
                config[key.strip()] = value.strip()
    return config

def run_queries():
    """Run all verification queries"""
    config = read_config()
    driver = GraphDatabase.driver(config['URI'], auth=(config['USERNAME'], config['PASSWORD']))
    
    print("="*60)
    print("FPL Knowledge Graph - Verification Query Results")
    print("="*60)
    
    with driver.session() as session:
        # Query 1
        print("\n1. How many gameweeks were played?")
        result = session.run("MATCH (g:Gameweek) RETURN count(g) AS total_gameweeks")
        print(f"   Answer: {result.single()['total_gameweeks']}")
        print(f"   Expected: 75")
        
        # Query 2
        print("\n2. How many player nodes were created?")
        result = session.run("MATCH (p:Player) RETURN count(p) AS total_players")
        print(f"   Answer: {result.single()['total_players']}")
        print(f"   Expected: 1513")
        
        # Query 3
        print("\n3. What teams were in 2021-22 but not in 2022-23?")
        query3 = """
        MATCH (s1:Season {season_name: "2021-22"})-[:HAS_GW]->(:Gameweek)-[:HAS_FIXTURE]->(f1:Fixture)
        MATCH (f1)-[:HAS_HOME_TEAM|HAS_AWAY_TEAM]->(t:Team)
        WITH collect(DISTINCT t.name) AS teams_2021_22
        MATCH (s2:Season {season_name: "2022-23"})-[:HAS_GW]->(:Gameweek)-[:HAS_FIXTURE]->(f2:Fixture)
        MATCH (f2)-[:HAS_HOME_TEAM|HAS_AWAY_TEAM]->(t2:Team)
        WITH teams_2021_22, collect(DISTINCT t2.name) AS teams_2022_23
        RETURN [team IN teams_2021_22 WHERE NOT team IN teams_2022_23] AS teams_only_in_2021_22
        """
        result = session.run(query3)
        teams = result.single()['teams_only_in_2021_22']
        print(f"   Answer: {sorted(teams)}")
        print(f"   Expected: ['Burnley', 'Norwich', 'Watford']")
        
        # Query 4
        print("\n4. Biggest total_point scorer in 2022-23?")
        query4 = """
        MATCH (p:Player)-[r:PLAYED_IN]->(f:Fixture {season: "2022-23"})
        RETURN p.player_name AS player, r.total_points AS points
        ORDER BY r.total_points DESC
        LIMIT 1
        """
        result = session.run(query4)
        record = result.single()
        print(f"   Answer: {record['points']} points by {record['player']}")
        print(f"   Expected: 23 points by Erling Haaland")
        
        # Query 5
        print("\n5. How many matches did Mohamed Elneny actually participate in?")
        query5 = """
        MATCH (p:Player)-[r:PLAYED_IN]->(:Fixture)
        WHERE p.player_name CONTAINS "Elneny" AND r.minutes > 0
        RETURN count(r) AS matches_participated
        """
        result = session.run(query5)
        print(f"   Answer: {result.single()['matches_participated']}")
        print(f"   Expected: 19")
        
        # Query 6 - sample
        print("\n6. Defender position validation (sample - Boubacar Traoré):")
        query6 = """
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
        WHERE player CONTAINS "Traoré"
        RETURN player, not_def_fixtures, total_fixtures, incorrect_fixtures AS fixture_details
        ORDER BY not_def_fixtures DESC
        LIMIT 1
        """
        result = session.run(query6)
        record = result.single()
        if record:
            print(f"   Player: {record['player']}")
            print(f"   Incorrect fixtures: {record['not_def_fixtures']}")
            print(f"   Total fixtures: {record['total_fixtures']}")
            print(f"   Sample fixture details: {record['fixture_details'][:2]}")
        
    driver.close()
    print("\n" + "="*60)
    print("✓ All verification queries completed!")
    print("="*60)

if __name__ == "__main__":
    run_queries()
