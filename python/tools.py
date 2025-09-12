from models import Place, Person, ArtPiece
from neo4j import GraphDatabase
import os
from typing import List
from dotenv import load_dotenv
from langchain_core.tools import tool



load_dotenv()
neo4j_uri:str = os.getenv("NEO4J_URI","bolt://localhost:7687")
neo4j_user:str = os.getenv("NEO4J_USER","neo4j")
neo4j_pw:str = os.getenv("NEO4J_PASSWORD",'password')
AUTH = (neo4j_user, neo4j_pw)

@tool
def count_artwork_in_museum(museum:str|List[str])-> dict[str,int]:
    """
    Use this tool to count the number of artworks by Austrian artists in one or more museums.

    - Input: The 'museum' input can be either a single museum name (a string) or a list of museum names (a list of strings).

    - Output: Returns a dictionary where keys are the museum names and values are the count of their artworks.
      The dictionary is automatically sorted to show the museum with the most artworks first.

    - Important Constraint: This tool ONLY counts artworks by artists known to be Austrian.

    - Use for:
      - Single counts: "How many artworks are in the Belvedere?"
      - Comparisons: "Which museum has more art, the Albertina or the Leopold Museum?" For these questions,
        call the tool with a list of the museums and use the sorted dictionary output to determine the winner.
    """
    if type(museum) == str:
        museum = [museum]
    lower_museum = list(map(str.lower, museum))
    with GraphDatabase.driver(neo4j_uri, auth=AUTH) as driver:
        records, _, _ = driver.execute_query("""
        match (a:ArtPiece)-[:STORED_IN]->(p:Place)
        where lower(p.name) in $museums
        RETURN p.name AS Place, count(a) AS NumberOfArtPieces
        """,parameters_={"museums":lower_museum},database_="viennart",)
        dict_out = dict(records)
    return dict_out 

@tool
def created_by(artPiece:str)-> Person:
    """
    Use this tool to find the creator of a specific artwork.

    - Input: The 'artPiece' must be the full, exact title of the artwork as mentioned by the user.
      Be precise and include any articles like 'the', 'a', or 'an'.
      For example, for the question "Who painted the kiss?", the input should be "The Kiss".

    - Use for: This is the primary tool for answering 'Who made X?' or 'Who is the artist of Y?' questions.
    """
    artPiece= artPiece.lower()
    with GraphDatabase.driver(neo4j_uri, auth=AUTH) as driver:
        records, _, _ = driver.execute_query("""
        match (a:ArtPiece)-[:CREATED_BY]->(p:Person)
        where lower(a.name) = $artPiece
        return p
        """,parameters_={"artPiece":artPiece},database_="viennart",)
        print(records)
        artist =Person(**records[0]['p'])
    return artist

@tool
def get_creations_of(person:str)->List[ArtPiece]:
    """
    Use this tool to get a list of all known artworks created by a specific person.

    - Input: The 'person' input should be the full name of the artist.

    - Use for: This is the best tool for questions like 'What did Klimt create?',
      'List the works of Schiele', or 'Show me paintings by X'.

    - Output's Utility: The tool returns a list of artworks. This list can be
      used to find the location of each artwork with other tools to answer
      more complex questions.
    """
    person = person.lower()
    with GraphDatabase.driver(neo4j_uri, auth=AUTH) as driver:
        records, _, _ = driver.execute_query("""
        match (p:Person)<-[:CREATED_BY]-(a:ArtPiece), 
        (a)-[:STORED_IN]->(b:Place)
        where lower(p.name) contains $artist_name
        return a.name as name , a.genre as genre, b.name  as place, p.name as creator, p.dob as dob
        """,parameters_={"artist_name":person},database_="viennart",)
        pieces: list = [ArtPiece(name= rec['name'], genre=rec['genre'],
                                 location=Place(name=rec['place']),creator=Person(name=rec['creator'],dob=rec['dob'])) for rec in records]
    return pieces 

@tool
def get_notable_work_of(person:str)->List[ArtPiece]:
    """
    Use this tool to get a curated list of a person's most famous or notable artworks.

    - Important: This tool returns a pre-defined list and CANNOT be filtered by a number (like 'top 5') or a type (like 'paintings'). For a full list of all works, use the 'get_creations_of' tool instead.

    - Input: The 'person' input must be the full name of the artist.

    - Use for: This is best for general questions like "What are some of Schiele's famous works?" or "Show me notable art by Klimt."
    """
    person = person.lower()
    with GraphDatabase.driver(neo4j_uri, auth=AUTH) as driver:
        records, _, _ = driver.execute_query("""
       match (p:Person)-[:NOTABLE_WORK]->(a:ArtPiece)
        where lower(p.name) contains 'klimt'
        return a.name as name, a.genre as genre
        """,parameters_={"artist_name":person},database_="viennart",)
        pieces: list = [ArtPiece(**rec) for rec in records]
    return pieces 

@tool
def get_location_artwork(artPiece:str)->Place:
    """
    Use this tool to find the current museum or location of a single, specific artwork.

    - Input: The 'artPiece' must be the full, exact title of the artwork.
      For example, for "Where is the Kiss located?", the input should be "The Kiss".

    - Use for: This is the primary tool for answering questions like "Where can I find X?" or "Which museum has Y?".

    - Hint: This tool is very useful as a second step after finding a list of artworks with another tool.
    """
    artPiece = artPiece.lower()
    with GraphDatabase.driver(neo4j_uri, auth=AUTH) as driver:
        records, _, _ = driver.execute_query("""
        match (a:ArtPiece)-[:STORED_IN]->(p:Place),
        (p)-[:BUILDING_TYPE]->(b:Building_type),
        (p)-[:LOCATED_IN]->(d:District)
        where lower(a.name) = $piece
        return p.name as name ,b.name as buildingType, d.name as district
        limit 1
        """,parameters_={"piece":artPiece},database_="viennart",)
        print(records[0])
        location: Place = Place(**records[0])
    return location


if __name__ == "__main__":
    museum = ['Belvedere','albertina', 'leopold museum']
    rec = count_artwork_in_museum.invoke({"museum": museum})
    print(rec)
    creator = created_by.invoke('The Kiss')
    print(creator)
    list_art = get_creations_of.invoke(creator.name)
    #print(list_art)
    notable_work = get_notable_work_of.invoke(creator.name)
    print(list_art)
    #loc = get_location_artwork.invoke(notable_work[0].name)
    #print(notable_work[0].name)
    #print(loc.name)