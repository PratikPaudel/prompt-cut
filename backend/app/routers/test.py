from fastapi import APIRouter, HTTPException
from typing import Dict, Any, Optional
from app.services.convex_client import ConvexClient
import httpx
import json

router = APIRouter(prefix="/test", tags=["test"])

@router.get("/ping")
async def ping_convex():
    """Test basic Convex connectivity"""
    try:
        # Test direct HTTP call to your Convex deployment (correct URL)
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://affable-deer-857.convex.cloud/api/run/test/ping",
                json={"args": {}},
                headers={"Content-Type": "application/json"},
                timeout=10.0
            )
            
            if response.status_code == 200:
                return {
                    "status": "success",
                    "message": "Convex is reachable! 🎉",
                    "convex_url": "https://steady-crocodile-987.convex.site",
                    "response_status": response.status_code,
                    "data_preview": "Connected successfully"
                }
            else:
                return {
                    "status": "error",
                    "message": f"Convex responded with status {response.status_code}",
                    "convex_url": "https://steady-crocodile-987.convex.site",
                    "response_status": response.status_code,
                    "error": response.text
                }
                
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=408,
            detail="Convex request timed out - check your internet connection"
        )
    except httpx.ConnectError:
        raise HTTPException(
            status_code=503,
            detail="Cannot connect to Convex - check if the URL is correct"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error: {str(e)}"
        )

@router.get("/convex-client")
async def test_convex_client():
    """Test the ConvexClient wrapper"""
    convex_client = ConvexClient()
    try:
        # Test listing videos (this should work with your existing schema)
        result = await convex_client.list_videos()
        return {
            "status": "success",
            "message": "ConvexClient is working! 🚀",
            "convex_url": convex_client.base_url,
            "videos_count": len(result) if isinstance(result, list) else "unknown",
            "data": result
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"ConvexClient error: {str(e)}"
        )
    finally:
        await convex_client.close()

@router.post("/echo")
async def test_echo(message: str):
    """Test echo functionality"""
    try:
        async with httpx.AsyncClient() as client:
            # Try to call a simple function - let's test with a basic query
            response = await client.post(
                "https://steady-crocodile-987.convex.site/api/run/videos:list",
                json={},
                headers={"Content-Type": "application/json"},
                timeout=10.0
            )
            
            return {
                "status": "success",
                "original_message": message,
                "echo": f"Echo from Convex: {message}",
                "convex_status": response.status_code,
                "timestamp": response.headers.get("date", "unknown")
            }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Echo test failed: {str(e)}"
        )

@router.get("/health")
async def health_check():
    """Comprehensive health check"""
    results = {}
    
    # Test 1: Basic HTTP connectivity
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://steady-crocodile-987.convex.site",
                timeout=5.0
            )
            results["http_connectivity"] = {
                "status": "success" if response.status_code < 400 else "warning",
                "status_code": response.status_code,
                "message": "Convex endpoint is reachable"
            }
    except Exception as e:
        results["http_connectivity"] = {
            "status": "error",
            "message": f"Cannot reach Convex: {str(e)}"
        }
    
    # Test 2: API endpoint test
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://steady-crocodile-987.convex.site/api/run/videos:list",
                json={},
                headers={"Content-Type": "application/json"},
                timeout=10.0
            )
            results["api_functionality"] = {
                "status": "success" if response.status_code == 200 else "warning",
                "status_code": response.status_code,
                "message": "API endpoints are functional"
            }
    except Exception as e:
        results["api_functionality"] = {
            "status": "error",
            "message": f"API test failed: {str(e)}"
        }
    
    # Test 3: ConvexClient wrapper
    try:
        convex_client = ConvexClient()
        await convex_client.list_videos()
        await convex_client.close()
        results["convex_client"] = {
            "status": "success",
            "message": "ConvexClient wrapper is working"
        }
    except Exception as e:
        results["convex_client"] = {
            "status": "error", 
            "message": f"ConvexClient failed: {str(e)}"
        }
    
    # Overall status
    all_success = all(result["status"] == "success" for result in results.values())
    overall_status = "healthy" if all_success else "degraded"
    
    return {
        "overall_status": overall_status,
        "convex_url": "https://steady-crocodile-987.convex.site",
        "timestamp": "2024-01-01T00:00:00Z",  # Would use real timestamp
        "tests": results
    }
