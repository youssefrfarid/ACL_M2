#!/usr/bin/env python3
"""
Search for any player with 'Traoré' in their name
"""

from neo4j import GraphDatabase

def read_config(config_file='config.txt'):
    config = {}
    with open(config_file, 'r') as f:
        for line in f:
            line = line.strip()
            if '=' in line and not line.startswith('#'):
                key, value = line.split('=', 1)
                config[key.strip()] = value.strip()
    return config

def search_traore():
    config = read_config()
    driver = GraphDatabase.driver(config['URI'], auth=(config['USERNAME'], config['PASSWORD']))
    
    print("="*70)
    print("Searching for ANY player with 'Traoré' in their name...")
    print("="*70)
    
    with driver.session() as session:
        # Search all players
        result = session.run("""
            MATCH (p:Player)
            WHERE p.player_name CONTAINS "Traoré" OR p.player_name CONTAINS "Traore"
            RETURN p.player_name AS name, p.player_element AS element
            ORDER BY p.player_name
        """)
        
        players = list(result)
        
        if players:
            print(f"\n✅ Found {len(players)} player(s) with 'Traoré' in name:\n")
            for player in players:
                print(f"   • {player['name']} (element: {player['element']})")
                
                # Check their position
                pos_result = session.run("""
                    MATCH (p:Player {player_name: $name, player_element: $element})-[:PLAYS_AS]->(pos:Position)
                    RETURN pos.name AS position
                """, name=player['name'], element=player['element'])
                
                pos_record = pos_result.single()
                if pos_record:
                    print(f"     Position: {pos_record['position']}")
                
                # Check fixture count
                fixture_result = session.run("""
                    MATCH (p:Player {player_name: $name, player_element: $element})-[:PLAYED_IN]->(f:Fixture)
                    RETURN count(f) AS fixture_count
                """, name=player['name'], element=player['element'])
                
                fixture_record = fixture_result.single()
                if fixture_record:
                    print(f"     Fixtures: {fixture_record['fixture_count']}")
                print()
        else:
            print("\n❌ No players found with 'Traoré' or 'Traore' in their name.")
            print("\nThe example in the PDF (Boubacar Traoré) is likely from different data.")
            print("\nHowever, we found these players with incorrect defender positions:\n")
            
            # Show all players with wrong positions
            all_wrong = session.run("""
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
                    r.total_points AS total_points
                WHERE def_score <> total_points
                WITH p.player_name AS player, count(*) AS incorrect_count
                MATCH (p2:Player {player_name: player})-[:PLAYED_IN]->(:Fixture)
                WITH player, incorrect_count, count(*) AS total_count
                RETURN player, incorrect_count, total_count
                ORDER BY incorrect_count DESC
                LIMIT 15
            """)
            
            for record in all_wrong:
                print(f"   • {record['player']}: {record['incorrect_count']}/{record['total_count']} incorrect")
    
    driver.close()

if __name__ == "__main__":
    search_traore()
