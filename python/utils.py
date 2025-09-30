from neo4j import GraphDatabase,Record
from neo4j.graph import Relationship
import os
from dotenv import load_dotenv
from collections import defaultdict


load_dotenv()
neo4j_uri:str = os.getenv("NEO4J_URI","bolt://localhost:7687")
neo4j_user:str = os.getenv("NEO4J_USER","neo4j")
neo4j_pw:str = os.getenv("NEO4J_PASSWORD",'password')
neo4j_db:str = os.getenv("NEO4J_DATABASE",'neo4j')
AUTH = (neo4j_user, neo4j_pw)


def get_knowledge_graph_schema()->str:
    """
    Use this tool to retrieve the schema of the kowledge graph. 
    The schema can help you understand the context of the data available and how it is all connected. 
    Use this tool as a starting point in your reasoning to better prepare a plan of action. 
    """
    with GraphDatabase.driver(neo4j_uri, auth=AUTH,database=neo4j_db) as driver:
        nodes,_,_ = driver.execute_query("""
        call db.schema.nodeTypeProperties()
        """)
        relationships,_,_ = driver.execute_query("""
        call db.schema.relTypeProperties()
        """)
        schema,_,_ = driver.execute_query("""
        call db.schema.visualization()
        """)
    # process the nodes properties 
    nodes_schema = get_nodes_schema(nodes=nodes)

    #process the relationships properties
    rels_schema = get_rel_schema(relationships=relationships)

    # process the connections in the schema
    connections_schema = get_connections_schema(schema=schema[0])

    #build the final schema description
    final_schema =  nodes_schema + '\n' + rels_schema + '\n' + connections_schema
    return final_schema

def get_nodes_schema(nodes:list[Record])->str:
    nodes_prop = defaultdict(list)
    for node in nodes:            
        name = node['nodeLabels'][0]
        prop_str = (
            f"{node['propertyName']}:{node['propertyTypes'][0]} "
            f"({'mandatory' if node['mandatory'] else 'optional'})"
        )
        nodes_prop[name].append(prop_str)
    
    schema_parts = []
    for node_type, properties in nodes_prop.items():
        properties_str = ", ".join(properties)
        schema_parts.append(f"({node_type} {{ {properties_str} }})")
    
    nodes_schema = "The graph contains the following nodes and properties: \n "
    nodes_schema += "\n ".join(schema_parts)
    return nodes_schema

def get_rel_schema(relationships:list[Record])->str:
    relationships_props = defaultdict(list)
    for rel_property in relationships:
        rel_type = rel_property['relType'].strip(':`')
        prop_name = rel_property.get('propertyName')
        if prop_name:
            prop_str = (
                f"{prop_name}:{rel_property['propertyTypes'][0]} "
                f"({'mandatory' if rel_property['mandatory'] else 'optional'})"
            )
            relationships_props[rel_type].append(prop_str)
        else:
            relationships_props.setdefault(rel_type, [])

    # 2. Build the final output string from the grouped data.
    schema_rels = []
    for rel_type, properties in sorted(relationships_props.items()):
        if properties:
            properties_str = ", ".join(properties)
            schema_rels.append(f"[:{rel_type} {{ {properties_str} }}]")
        else:
            # If there are no properties, just list the relationship type
            schema_rels.append(f"[:{rel_type}]")
    relationships_schema = 'The graph is composed of the following relationships and the following properties: \n '
    relationships_schema+= "\n ".join(schema_rels)
    return relationships_schema

def get_connections_schema(schema:Record)->str:
    relationships_list: list[Relationship] = schema['relationships']
    connection_strings = set()
    for rel in relationships_list:
        start_node:str = rel.nodes[0]['name']
        end_node: str = rel.nodes[1]['name']
        rel_type:str = rel.type
        formatted_string = f"({start_node})-[:{rel_type}]->({end_node})"
        connection_strings.add(formatted_string)
    connections_schema = 'The following connections exist in the graph: \n '
    connections_schema += "\n ".join(sorted(list(connection_strings)))
    return connections_schema

