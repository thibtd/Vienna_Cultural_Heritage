from neo4j import GraphDatabase,Result,Driver
import os
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

load_dotenv()
neo4j_uri:str = os.getenv("NEO4J_URI","bolt://localhost:7687")
neo4j_user:str = os.getenv("NEO4J_USER","neo4j")
neo4j_pw:str = os.getenv("NEO4J_PASSWORD",'password')
neo4j_db:str = os.getenv("NEO4J_DATABASE",'neo4j')
AUTH = (neo4j_user, neo4j_pw)


def create_embeddings_Person()->None:
    model:SentenceTransformer = emebedding_model()
    driver = GraphDatabase.driver(neo4j_uri, auth=AUTH)
    driver.verify_connectivity()
    batch_size = 100
    batch_n = 1
    person_with_embeddings = []
    with driver.session(database=neo4j_db) as session:
        results:Result = session.run("""MATCH (p:Person)
        OPTIONAL MATCH (p)<-[:CREATED_BY]-(a:ArtPiece)
        OPTIONAL MATCH (p)-[:PART_OF]->(m:Movement)
        OPTIONAL MATCH (p)-[:NOTABLE_WORK]->(nw:ArtPiece)
        OPTIONAL MATCH (p)-[:HAS_STUDENT]->(s:Person)
        OPTIONAL MATCH (p)<-[:STUDENT_OF]-(mentor:Person)
        OPTIONAL MATCH (p)-[:OCCUPATION]->(o:Occupation)
        OPTIONAL MATCH (p)-[:BORN_IN]->(b:City)
        RETURN p.name AS name, p.dob AS dob, collect(DISTINCT o.name) as occupations,
        collect(DISTINCT b.name) as birth_place, collect(DISTINCT mentor.name) AS mentors,
        collect(DISTINCT a.name) AS creations, collect(DISTINCT nw.name) AS notable_works,
        collect(DISTINCT m.name) AS movements, collect(DISTINCT s.name) AS students
        """)
        for record in results:
            text_parts:list = []
            if record['name']:
                text_parts.append(f"Person: {record['name']}.")
                if record['dob']:
                    text_parts.append(f"Born on: {record['dob'].to_native().strftime('%Y-%m-%d')}.")
                if record['birth_place']:
                    text_parts.append(f"Is born in {', '.join(record['birth_place'])}.")
                if record['occupations']:
                    text_parts.append(f"Is know for their work as {', '.join(record['occupations'])}.")
                if record['mentors']:
                    text_parts.append(f"They were mentored by {', '.join(record['mentors'])}.")
                if record['students']:
                    text_parts.append(f"Had {', '.join(record['students'])} as students.")
                if record['creations']:
                    num_creations = len(record['creations'])
                    text_parts.append(f"Their works included: {', '.join(record['creations'][:min(num_creations,5)])}.")
                if record['notable_works']:
                    text_parts.append(f"Their most notable works are {', '.join(record['notable_works'])}.")
                if record['movements']:
                    text_parts.append(f"They are associated with the following movements: {', '.join(record['movements'])}.")
                text_full = ' '.join(text_parts)
                #print(text_full)
                person_with_embeddings.append({
                    'name': record.get('name'),
                    'embedding': model.encode(text_full)
                })
            else: 
                pass
            if len(person_with_embeddings) == batch_size:
                import_batch(driver, person_with_embeddings,'Person', batch_n)
                person_with_embeddings = []
                batch_n += 1

        # Flush last batch
        import_batch(driver, person_with_embeddings,'Person', batch_n)
        print(person_with_embeddings)

    # Import complete, show counters
    records, _, _ = driver.execute_query('''
    MATCH (p:Person WHERE p.embedding IS NOT NULL)
    RETURN count(*) AS countPersonWithEmbeddings, size(p.embedding) AS embeddingSize
    ''', database_=neo4j_db,)
    print(f"""
        Embeddings generated and attached to nodes.
        Person nodes with embeddings: {records[0].get('countPersonWithEmbeddings')}.
        Embedding size: {records[0].get('embeddingSize')}.
            """)


def create_embeddings_ArtPiece()->None:
    model:SentenceTransformer = emebedding_model()
    driver:Driver = GraphDatabase.driver(neo4j_uri, auth=AUTH)
    driver.verify_connectivity()
    batch_size:int = 100
    batch_n:int = 1
    art_with_embeddings:list = []
    with driver.session(database=neo4j_db) as session:
        result:Result = session.run("""
        MATCH (a:ArtPiece)
        MATCH (a)-[:CREATED_BY]->(p:Person)
        OPTIONAL MATCH (a)<-[:NOTABLE_WORK]-(p2:Person)
        OPTIONAL MATCH (a)-[:STORED_IN]->(pl:Place)
        OPTIONAL MATCH (a)-[:ART_TYPE]->(t:ArtType)
        OPTIONAL MATCH (a)-[:BELONGS_TO]->(m:Movement)
        return a.name as name, a.genre as genre , p.name as creator, 
        p2.name as is_notable_work, collect(DISTINCT pl.name) as museums, 
        collect(DISTINCT t.name) as artTypes, collect(DISTINCT m.name) as movements
        """)
        for record in result:
            text_parts:list = []
            if record['name']:
                text_parts.append(f" The Art piece '{record['name']}'")
                if record['genre']:
                    text_parts.append(f"is a {record['genre']}.")
                if record['creator']:
                    text_parts.append(f"""It was created by {record['creator']} {' and is considered to be one of their best works.' if record['is_notable_work'] else '.'}""")
                if record['artTypes']:
                    text_parts.append(f'The piece is a {', '.join(record['artTypes'])}.')
                if record['movements']:
                    text_parts.append(f'It belongs to the {', '.join(record["movements"])} movement(s).')
                if record['museums']:
                    text_parts.append(f'It is stored in {', '.join(record["museums"])}.')
                text_full = ' '.join(text_parts)
                
                art_with_embeddings.append({
                    'name': record.get('name'),
                    'embedding': model.encode(text_full)})
            else: 
                pass
            if len(art_with_embeddings) == batch_size:
                import_batch(driver, art_with_embeddings,'ArtPiece', batch_n)
                art_with_embeddings = []
                batch_n += 1

        # Flush last batch
        import_batch(driver, art_with_embeddings,'ArtPiece', batch_n)
        print(art_with_embeddings)

    # Import complete, show counters
    records, _, _ = driver.execute_query('''
    MATCH (a:ArtPiece WHERE a.embedding IS NOT NULL)
    RETURN count(*) AS countPersonWithEmbeddings, size(a.embedding) AS embeddingSize
    ''', database_=neo4j_db,)
    print(f"""
        Embeddings generated and attached to nodes.
        ArtPiece nodes with embeddings: {records[0].get('countPersonWithEmbeddings')}.
        Embedding size: {records[0].get('embeddingSize')}.
            """)


def create_embedings_place()->None:
    model:SentenceTransformer = emebedding_model()
    driver:Driver = GraphDatabase.driver(neo4j_uri, auth=AUTH)
    driver.verify_connectivity()
    batch_size:int = 100
    batch_n:int = 1
    place_with_embeddings:list = []
    with driver.session(database=neo4j_db) as session:
        result:Result = session.run(""" 
        MATCH (p:Place)
        OPTIONAL MATCH (p)-[:LOCATED_IN]->(d:District)
        OPTIONAL MATCH (p)-[:BUILDING_TYPE]->(bt:Building_type)
        OPTIONAL MATCH (p)-[:HAS_STYLE]->(s:Architectural_style)
        OPTIONAL MATCH (p)-[:HAS_PART]->(ap:Place)
        OPTIONAL MATCH (p)-[:IS_PART_OF]->(ipo:Place)
        OPTIONAL MATCH (p)-[:BUILT_BY]->(a:Person)
        OPTIONAL MATCH (p)<-[:HAS_WORKS_IN]-(pe:Person)
        return p.name as name, d.name as district, collect(DISTINCT bt.name) as building_type, 
        collect(DISTINCT s.name) as archit_style, collect(distinct ap.name) as has_part, collect(distinct ipo.name) as is_part_of,
         collect(distinct a.name) as architect, collect(distinct pe.name) as holds_works_of
        """)
        for record in result:
            text_parts=[]
            if record['name']:
                text_parts.append(f'{record["name"]}')
                if record['building_type']:
                    text_parts.append(f"is a {', '.join(record['building_type'])}")
                if record['district']:
                    text_parts.append(f"located in the {record['district']} of Vienna.")
                if record['architect']:
                    text_parts.append(f"It was built by {', '.join(record['architect'])}.")
                if record['archit_style']:
                    text_parts.append(f"the style of the building is {', '.join(record['archit_style'])}.")
                if record['has_part']:
                    text_parts.append(f"{', '.join(record['has_part'])} are also part of the building.")
                if record['is_part_of']:
                    text_parts.append(f"The building is part of {', '.join(record['is_part_of'])}.")
                if record['holds_works_of']:
                    text_parts.append(f"Works by {', '.join(record['holds_works_of'])} are stored here.")
                                
                text_full = ' '.join(text_parts)
                
                place_with_embeddings.append({
                    'name': record.get('name'),
                    'embedding': model.encode(text_full)})
            else: 
                pass
            if len(place_with_embeddings) == batch_size:
                import_batch(driver, place_with_embeddings,'Place', batch_n)
                place_with_embeddings = []
                batch_n += 1

        # Flush last batch
        import_batch(driver, place_with_embeddings,'Place', batch_n)
        print(place_with_embeddings)

    # Import complete, show counters
    records, _, _ = driver.execute_query('''
    MATCH (a:Place WHERE a.embedding IS NOT NULL)
    RETURN count(*) AS countPersonWithEmbeddings, size(a.embedding) AS embeddingSize
    ''', database_=neo4j_db,)
    print(f"""
        Embeddings generated and attached to nodes.
        Place nodes with embeddings: {records[0].get('countPersonWithEmbeddings')}.
        Embedding size: {records[0].get('embeddingSize')}.
            """)


def import_batch(driver:Driver, nodes_with_embeddings:list,node_name:str, batch_n:int):
    if node_name in ['Person','ArtPiece','Occupation','Institution','Movement','Group','Place',
                         'ArtType','City','Building_type','District','Architectural_style']:
        # Add embeddings to Movie nodes
        query = f"""
        UNWIND $node_import as node_import
        MATCH (p:{node_name} {{name: node_import.name}})
        CALL db.create.setNodeVectorProperty(p, 'embedding', node_import.embedding)
        """
        driver.execute_query(query, {'node_import':nodes_with_embeddings,'node_name':node_name}, database_=neo4j_db)
        print(f'Processed batch {batch_n}.') 
    else:
        raise ValueError(f'{node_name} is not a Node in the Database.')
    
def emebedding_model()->SentenceTransformer:
    model = SentenceTransformer("Qwen/Qwen3-Embedding-0.6B")
    return model

def main():
    create_embeddings_ArtPiece()
    create_embedings_place()

if __name__ == '__main__':
    main()