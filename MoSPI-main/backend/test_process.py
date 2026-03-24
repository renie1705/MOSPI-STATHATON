from nesseter_processor import NesseterProcessor
import os

def test_process():
    processor = NesseterProcessor(db_path="test_nesseter.db")
    # Mock content: simple CSV in .nesseter (UTF-8)
    content = b"id,name,age\n1,Alpha,25\n2,Beta,30"
    
    try:
        print("Starting process...")
        result = processor.process_file("test.nesseter", content)
        print("Process Successful!")
        print(f"Table: {result['table_name']}")
        print(f"Rows: {result['row_count']}")
        
        # Cleanup
        if os.path.exists("test_nesseter.db"):
            os.remove("test_nesseter.db")
    except Exception as e:
        print(f"Process Failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_process()
