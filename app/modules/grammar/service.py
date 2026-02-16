import httpx
from typing import Dict
import logging

logger = logging.getLogger(__name__)

class GrammarService:
    """Grammar checking service using LanguageTool API"""
    
    @staticmethod
    async def check_grammar(text: str) -> Dict:
        """
        Check grammar using LanguageTool API
        
        Free tier: 20 requests/minute
        """
        url = "https://api.languagetool.org/v2/check"
        
        data = {
            "text": text,
            "language": "en-US"
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, data=data)
                response.raise_for_status()
                
                result = response.json()
                
                # Parse errors
                errors = []
                for match in result.get('matches', []):
                    errors.append({
                        "message": match['message'],
                        "offset": match['offset'],
                        "length": match['length'],
                        "replacements": [r['value'] for r in match.get('replacements', [])[:3]],
                        "context": match['context']['text']
                    })
                
                return {
                    "errors_count": len(errors),
                    "errors": errors
                }
        
        except httpx.HTTPError as e:
            logger.error(f"Grammar check failed: {e}")
            return {
                "errors_count": 0,
                "errors": [],
                "error": f"Grammar check failed: {str(e)}"
            }

grammar_service = GrammarService()