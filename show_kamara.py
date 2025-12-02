#!/usr/bin/env python3
"""
Show Boubacar Kamara (the actual player with most incorrect defender fixtures)
"""

from neo4j import GraphDatabase
import json

def read_config(config_file='config.txt'):
    config = {}
    with open(config_file, 'r') as f:
        for line in f:
            line = line.strip()
            if '=' in line and not line.startswith('#'):
                key, value = line.split('=', 1)
                config[key.strip()] = value.strip()
    return config

def show_boubacar_kamara():
    config = read_config()
    driver = GraphDatabase.driver(config['URI'], auth=(config['USERNAME'], config['PASSWORD']))
    
    print("="*70)
    print("Boubacar Kamara - Defender Position Validation")
    print("(Actual player in your data with most incorrect defender fixtures)")
    print("="*70)
    
    with driver.session() as session:
        query = """
        MATCH (p:Player {player_name: "Boubacar Kamara"})-[:PLAYS_AS]->(pos:Position {name: "DEF"})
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
        """
        
        result = session.run(query)
        record = result.single()
        
        if record:
            player = record['player']
            not_def = record['not_def_fixtures']
            total = record['total_fixtures']
            details = record['fixture_details']
            
            print(f"\n✅ Found: {player}")
            print(f"   Incorrect Defender Fixtures: {not_def}")
            print(f"   Total Fixtures: {total}")
            print(f"\n   First 5 Fixture Details:")
            print("   " + "="*60)
            
            for i, fixture in enumerate(details[:5], 1):
                print(f"\n   Fixture {i}:")
                print(f"     Season: {fixture['season']}")
                print(f"     Fixture Number: {fixture['fixture_number']}")
                print(f"     Defender Score (calculated): {fixture['def_score']}")
                print(f"     Actual Total Points: {fixture['total_points']}")
                print(f"     Matches Defender: {fixture['matches_def']}")
            
            if len(details) > 5:
                print(f"\n   ... and {len(details) - 5} more incorrect fixtures")
            
            print("\n" + "="*70)
            print("JSON Format (first 2 fixtures):")
            print("="*70)
            
            output = {
                "player": player,
                "not_def_fixtures": not_def,
                "total_fixtures": total,
                "fixture_details": details[:2]  # Show first 2 like PDF example
            }
            print(json.dumps(output, indent=2))
    
    driver.close()

if __name__ == "__main__":
    show_boubacar_kamara()
