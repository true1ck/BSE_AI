"""
Elasticsearch integration for BSE Announcements platform
Implements the exact index design from your specification
"""

import logging
import json
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from elasticsearch import Elasticsearch, exceptions as es_exceptions

logger = logging.getLogger(__name__)


class ElasticsearchManager:
    """Manages Elasticsearch operations for BSE announcements"""
    
    def __init__(self, config: dict):
        """Initialize Elasticsearch manager"""
        self.config = config
        self.es_config = config.get('elasticsearch', {})
        self.es_client = None
        self.index_name = self.es_config.get('index_name', 'announcements_index')
        
        if self.es_config.get('enabled', False):
            self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Elasticsearch client"""
        try:
            host = self.es_config.get('host', 'localhost')
            port = self.es_config.get('port', 9200)
            
            self.es_client = Elasticsearch(
                [{'host': host, 'port': port}],
                timeout=30,
                max_retries=3,
                retry_on_timeout=True
            )
            
            # Test connection
            if self.es_client.ping():
                logger.info(f"Connected to Elasticsearch at {host}:{port}")
                self._create_index_if_not_exists()
            else:
                logger.error("Failed to connect to Elasticsearch")
                self.es_client = None
                
        except Exception as e:
            logger.error(f"Failed to initialize Elasticsearch client: {e}")
            self.es_client = None
    
    def _create_index_if_not_exists(self):
        """Create index with your exact mapping specification"""
        
        if not self.es_client:
            return
        
        # Your exact index mapping specification
        index_mapping = {
            "mappings": {
                "properties": {
                    "announcement_id": {"type": "integer"},
                    "company_id": {"type": "integer"},
                    "company_name": {"type": "keyword"},
                    "bse_code": {"type": "keyword"},
                    "announcement_type": {"type": "keyword"},
                    "category": {"type": "keyword"},
                    "headline": {"type": "text"},
                    "full_text": {"type": "text"},
                    "pdf_url": {"type": "keyword"},
                    "announcement_date": {"type": "date"},
                    "impact_score": {"type": "float"},
                    "entities": {
                        "type": "nested",
                        "properties": {
                            "name": {"type": "text"},
                            "type": {"type": "keyword"}
                        }
                    }
                }
            }
        }
        
        try:
            if not self.es_client.indices.exists(index=self.index_name):
                self.es_client.indices.create(index=self.index_name, body=index_mapping)
                logger.info(f"Created Elasticsearch index: {self.index_name}")
            else:
                logger.info(f"Elasticsearch index {self.index_name} already exists")
                
        except es_exceptions.RequestError as e:
            logger.error(f"Failed to create Elasticsearch index: {e}")
    
    def index_announcement(self, announcement_data: dict, entities: List[dict] = None) -> bool:
        """Index a single announcement"""
        
        if not self.es_client:
            logger.warning("Elasticsearch not available, skipping indexing")
            return False
        
        try:
            # Prepare document according to your mapping
            doc = {
                "announcement_id": announcement_data.get('announcement_id'),
                "company_id": announcement_data.get('company_id'),
                "company_name": announcement_data.get('company_name'),
                "bse_code": announcement_data.get('bse_code'),
                "announcement_type": announcement_data.get('announcement_type'),
                "category": announcement_data.get('category'),
                "headline": announcement_data.get('headline'),
                "full_text": announcement_data.get('full_text'),
                "pdf_url": announcement_data.get('pdf_url'),
                "announcement_date": announcement_data.get('announcement_date'),
                "impact_score": announcement_data.get('impact_score', 0.0),
                "entities": []
            }
            
            # Add entities in nested format
            if entities:
                doc["entities"] = [
                    {
                        "name": entity.get('name'),
                        "type": entity.get('entity_type')
                    }
                    for entity in entities
                ]
            
            # Index the document
            response = self.es_client.index(
                index=self.index_name,
                id=announcement_data.get('announcement_id'),
                body=doc
            )
            
            logger.debug(f"Indexed announcement {announcement_data.get('announcement_id')}: {response['result']}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to index announcement {announcement_data.get('announcement_id')}: {e}")
            return False
    
    def bulk_index_announcements(self, announcements_data: List[dict]) -> Dict[str, int]:
        """Bulk index multiple announcements"""
        
        if not self.es_client:
            logger.warning("Elasticsearch not available, skipping bulk indexing")
            return {"successful": 0, "failed": 0}
        
        actions = []
        for announcement_data in announcements_data:
            doc = {
                "announcement_id": announcement_data.get('announcement_id'),
                "company_id": announcement_data.get('company_id'),
                "company_name": announcement_data.get('company_name'),
                "bse_code": announcement_data.get('bse_code'),
                "announcement_type": announcement_data.get('announcement_type'),
                "category": announcement_data.get('category'),
                "headline": announcement_data.get('headline'),
                "full_text": announcement_data.get('full_text'),
                "pdf_url": announcement_data.get('pdf_url'),
                "announcement_date": announcement_data.get('announcement_date'),
                "impact_score": announcement_data.get('impact_score', 0.0),
                "entities": announcement_data.get('entities', [])
            }
            
            action = {
                "_index": self.index_name,
                "_id": announcement_data.get('announcement_id'),
                "_source": doc
            }
            actions.append(action)
        
        try:
            from elasticsearch.helpers import bulk
            success_count, failed_items = bulk(self.es_client, actions)
            
            logger.info(f"Bulk indexed {success_count} announcements, {len(failed_items)} failed")
            return {"successful": success_count, "failed": len(failed_items)}
            
        except Exception as e:
            logger.error(f"Bulk indexing failed: {e}")
            return {"successful": 0, "failed": len(announcements_data)}
    
    def search_announcements(self, query: str, filters: dict = None, size: int = 100) -> Dict[str, Any]:
        """Search announcements with filters"""
        
        if not self.es_client:
            logger.warning("Elasticsearch not available")
            return {"hits": [], "total": 0}
        
        # Build search query
        search_body = {
            "query": {
                "bool": {
                    "must": [],
                    "filter": []
                }
            },
            "size": size,
            "sort": [
                {"announcement_date": {"order": "desc"}},
                {"impact_score": {"order": "desc"}}
            ]
        }
        
        # Add text search
        if query:
            search_body["query"]["bool"]["must"].append({
                "multi_match": {
                    "query": query,
                    "fields": ["headline", "full_text", "company_name"]
                }
            })
        else:
            search_body["query"]["bool"]["must"].append({"match_all": {}})
        
        # Add filters
        if filters:
            if filters.get('company_name'):
                search_body["query"]["bool"]["filter"].append({
                    "term": {"company_name": filters['company_name']}
                })
            
            if filters.get('category'):
                search_body["query"]["bool"]["filter"].append({
                    "term": {"category": filters['category']}
                })
            
            if filters.get('date_range'):
                search_body["query"]["bool"]["filter"].append({
                    "range": {
                        "announcement_date": {
                            "gte": filters['date_range']['start'],
                            "lte": filters['date_range']['end']
                        }
                    }
                })
            
            if filters.get('min_impact_score'):
                search_body["query"]["bool"]["filter"].append({
                    "range": {
                        "impact_score": {"gte": filters['min_impact_score']}
                    }
                })
        
        try:
            response = self.es_client.search(index=self.index_name, body=search_body)
            
            return {
                "hits": [hit["_source"] for hit in response["hits"]["hits"]],
                "total": response["hits"]["total"]["value"],
                "max_score": response["hits"]["max_score"]
            }
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return {"hits": [], "total": 0}
    
    def search_entities(self, entity_name: str, entity_type: str = None) -> Dict[str, Any]:
        """Search announcements by entity information"""
        
        if not self.es_client:
            return {"hits": [], "total": 0}
        
        # Build nested query for entities
        nested_query = {
            "nested": {
                "path": "entities",
                "query": {
                    "bool": {
                        "must": [
                            {"match": {"entities.name": entity_name}}
                        ]
                    }
                }
            }
        }
        
        if entity_type:
            nested_query["nested"]["query"]["bool"]["must"].append({
                "term": {"entities.type": entity_type}
            })
        
        search_body = {
            "query": nested_query,
            "size": 100,
            "sort": [{"announcement_date": {"order": "desc"}}]
        }
        
        try:
            response = self.es_client.search(index=self.index_name, body=search_body)
            
            return {
                "hits": [hit["_source"] for hit in response["hits"]["hits"]],
                "total": response["hits"]["total"]["value"]
            }
            
        except Exception as e:
            logger.error(f"Entity search failed: {e}")
            return {"hits": [], "total": 0}
    
    def get_analytics(self) -> Dict[str, Any]:
        """Get analytics data from Elasticsearch"""
        
        if not self.es_client:
            return {}
        
        try:
            # Company distribution
            company_agg = self.es_client.search(
                index=self.index_name,
                body={
                    "size": 0,
                    "aggs": {
                        "companies": {
                            "terms": {"field": "company_name", "size": 20}
                        }
                    }
                }
            )
            
            # Category distribution
            category_agg = self.es_client.search(
                index=self.index_name,
                body={
                    "size": 0,
                    "aggs": {
                        "categories": {
                            "terms": {"field": "category", "size": 10}
                        }
                    }
                }
            )
            
            # Impact score statistics
            impact_agg = self.es_client.search(
                index=self.index_name,
                body={
                    "size": 0,
                    "aggs": {
                        "impact_stats": {
                            "stats": {"field": "impact_score"}
                        }
                    }
                }
            )
            
            return {
                "companies": company_agg["aggregations"]["companies"]["buckets"],
                "categories": category_agg["aggregations"]["categories"]["buckets"],
                "impact_stats": impact_agg["aggregations"]["impact_stats"]
            }
            
        except Exception as e:
            logger.error(f"Analytics query failed: {e}")
            return {}
    
    def delete_announcement(self, announcement_id: int) -> bool:
        """Delete announcement from index"""
        
        if not self.es_client:
            return False
        
        try:
            response = self.es_client.delete(
                index=self.index_name,
                id=announcement_id
            )
            logger.debug(f"Deleted announcement {announcement_id}: {response['result']}")
            return True
            
        except es_exceptions.NotFoundError:
            logger.warning(f"Announcement {announcement_id} not found in index")
            return True  # Consider it successful since it's not there
        except Exception as e:
            logger.error(f"Failed to delete announcement {announcement_id}: {e}")
            return False
    
    def close(self):
        """Close Elasticsearch connection"""
        if self.es_client:
            self.es_client.close()
            logger.info("Elasticsearch connection closed")
