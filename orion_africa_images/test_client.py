"""
Test script to simulate a mobile app sending images for analysis.
This acts as a frontend simulator for testing the microservice.
"""
import os
import time
import requests
import json
from typing import List

# Configuration
API_BASE_URL = "http://localhost:8000"
TEST_IMAGES_DIR = "test_images"

def create_test_images_directory():
    """Create test images directory and add sample images (if available)."""
    os.makedirs(TEST_IMAGES_DIR, exist_ok=True)
    print(f"Created test images directory: {TEST_IMAGES_DIR}")
    print("Please add some test images (car, house, furniture, etc.) to this directory before running the test.")

def find_test_images() -> List[str]:
    """Find all image files in the test images directory."""
    if not os.path.exists(TEST_IMAGES_DIR):
        return []
    
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff'}
    image_files = []
    
    for filename in os.listdir(TEST_IMAGES_DIR):
        if any(filename.lower().endswith(ext) for ext in image_extensions):
            image_files.append(os.path.join(TEST_IMAGES_DIR, filename))
    
    return image_files

def test_api_health():
    """Test if the API is running and healthy."""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            print("✓ API is healthy and running")
            return True
        else:
            print(f"✗ API health check failed: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"✗ Failed to connect to API: {e}")
        return False

def submit_batch(image_files: List[str]) -> str:
    """Submit a batch of images for analysis."""
    if not image_files:
        raise ValueError("No image files provided")
    
    print(f"\\nSubmitting batch with {len(image_files)} images...")
    
    # Prepare files for upload
    files = []
    for image_path in image_files:
        filename = os.path.basename(image_path)
        with open(image_path, 'rb') as f:
            files.append(('files', (filename, f.read(), 'image/jpeg')))
    
    try:
        # Submit the batch
        response = requests.post(
            f"{API_BASE_URL}/analysis/create_batch",
            files=files,
            timeout=30
        )
        
        if response.status_code == 202:
            result = response.json()
            batch_id = result['batch_id']
            print(f"✓ Batch submitted successfully!")
            print(f"  Batch ID: {batch_id}")
            print(f"  Status: {result['status']}")
            print(f"  Total files: {result['total_files']}")
            print(f"  Estimated completion: {result['estimated_completion_time']}")
            return batch_id
        else:
            print(f"✗ Failed to submit batch: {response.status_code}")
            print(f"  Error: {response.text}")
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"✗ Failed to submit batch: {e}")
        return None

def check_batch_status(batch_id: str) -> dict:
    """Check the status of a batch."""
    try:
        response = requests.get(f"{API_BASE_URL}/analysis/batch/{batch_id}/status", timeout=10)
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Failed to check status: {response.status_code}")
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"Failed to check status: {e}")
        return None

def wait_for_completion(batch_id: str, max_wait_time: int = 300) -> dict:
    """Wait for batch processing to complete."""
    print(f"\\nWaiting for batch {batch_id} to complete...")
    
    start_time = time.time()
    last_status = None
    
    while time.time() - start_time < max_wait_time:
        status = check_batch_status(batch_id)
        
        if not status:
            time.sleep(5)
            continue
        
        current_status = status.get('status')
        
        # Print status if it changed
        if current_status != last_status:
            print(f"Status: {current_status}")
            if 'current_step' in status:
                print(f"  Current step: {status['current_step']}")
            if 'progress' in status:
                print(f"  Progress: {status['progress']}%")
        
        last_status = current_status
        
        if current_status == 'completed':
            print("✓ Batch processing completed!")
            return status
        elif current_status == 'failed':
            print("✗ Batch processing failed!")
            if 'error' in status:
                print(f"  Error: {status['error']}")
            return status
        
        time.sleep(5)  # Wait 5 seconds before checking again
    
    print("✗ Timeout waiting for batch completion")
    return None

def get_batch_result(batch_id: str) -> dict:
    """Get the final result of a completed batch."""
    try:
        response = requests.get(f"{API_BASE_URL}/analysis/batch/{batch_id}/result", timeout=10)
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Failed to get result: {response.status_code}")
            print(f"Error: {response.text}")
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"Failed to get result: {e}")
        return None

def print_analysis_summary(result: dict):
    """Print a summary of the analysis results."""
    if not result:
        print("No result to display")
        return
    
    print("\\n" + "="*60)
    print("ANALYSIS RESULTS SUMMARY")
    print("="*60)
    
    print(f"Batch ID: {result.get('batch_id', 'Unknown')}")
    print(f"Analysis Time: {result.get('analysis_timestamp', 'Unknown')}")
    print(f"Images Processed: {result.get('total_images_processed', 0)}")
    print(f"Assets Detected: {result.get('total_assets_detected', 0)}")
    
    # Credit Features
    features = result.get('credit_features', {})
    print(f"\\n📊 CREDIT SCORING FEATURES:")
    print(f"  Total Asset Value: ${features.get('total_asset_value', 0):,.2f}")
    print(f"  Asset Diversity Score: {features.get('asset_diversity_score', 0)}")
    print(f"  Average Asset Condition: {features.get('average_asset_condition', 0)}/10")
    print(f"  Location Stability Score: {features.get('location_stability_score', 0)}/10")
    print(f"  Asset-to-Device Ratio: {features.get('asset_to_device_ratio', 0)}")
    
    # Asset Categories
    print(f"\\n📋 ASSET CATEGORIES:")
    categories = features.get('asset_categories', {})
    for category, count in categories.items():
        print(f"  {category}: {count} items")
    
    # Device Information
    device_model = features.get('primary_device_model')
    if device_model:
        print(f"\\n📱 DEVICE INFO:")
        print(f"  Primary Device: {device_model}")
        print(f"  Device Tier Score: {features.get('primary_device_tier_score', 0)}")
        print(f"  Unique Devices: {features.get('unique_devices_count', 0)}")
    
    # Summary Statistics
    summary = result.get('summary', {})
    print(f"\\n📈 SUMMARY:")
    print(f"  Unique Asset Types: {summary.get('unique_asset_types', 0)}")
    print(f"  Has Location Data: {summary.get('has_location_data', False)}")
    print(f"  Total Estimated Value: ${summary.get('total_estimated_value', 0):,.2f}")
    
    print("="*60)

def main():
    """Main test function."""
    print("Orion Africa Image Analysis - Test Client")
    print("="*50)
    
    # Step 1: Check API health
    if not test_api_health():
        print("\\nPlease make sure the API is running:")
        print("1. Start Redis: redis-server")
        print("2. Start Celery worker: celery -A celery_app worker --loglevel=info")
        print("3. Start API: python api.py")
        return
    
    # Step 2: Create test images directory
    create_test_images_directory()
    
    # Step 3: Find test images
    image_files = find_test_images()
    
    if not image_files:
        print(f"\\nNo test images found in {TEST_IMAGES_DIR}/")
        print("Please add some test images (JPG, PNG, etc.) to test the system.")
        print("Example images: car.jpg, house.png, furniture.jpg")
        return
    
    print(f"\\nFound {len(image_files)} test images:")
    for img in image_files:
        print(f"  - {os.path.basename(img)}")
    
    # Step 4: Submit batch
    batch_id = submit_batch(image_files)
    if not batch_id:
        return
    
    # Step 5: Wait for completion
    final_status = wait_for_completion(batch_id)
    if not final_status or final_status.get('status') != 'completed':
        return
    
    # Step 6: Get and display results
    result = get_batch_result(batch_id)
    if result:
        print_analysis_summary(result)
        
        # Save result to file
        output_file = f"analysis_result_{batch_id}.json"
        with open(output_file, 'w') as f:
            json.dump(result, f, indent=2)
        print(f"\\n💾 Full result saved to: {output_file}")
    
    print("\\n✅ Test completed successfully!")

if __name__ == "__main__":
    main()
