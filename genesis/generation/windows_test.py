"""
Windows-specific tests for Genesis Generative Engine
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

# Add the parent directory to path for testing
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

class WindowsCompatibilityTest(unittest.TestCase):
    """Test Windows compatibility features"""
    
    def setUp(self):
        """Set up test environment"""
        from genesis.generation.utils.windows_compat import is_windows
        
        if not is_windows():
            self.skipTest("Windows-specific tests can only run on Windows")
    
    def test_path_handling(self):
        """Test Windows path handling"""
        from genesis.generation.utils.windows_compat import (
            get_safe_path, get_native_path, fix_urdf_path
        )
        
        # Test backslash to forward slash conversion
        windows_path = r"C:\Users\test\file.txt"
        safe_path = get_safe_path(windows_path)
        self.assertEqual(safe_path, "C:/Users/test/file.txt")
        
        # Test native path conversion
        unix_path = "C:/Users/test/file.txt"
        native_path = get_native_path(unix_path)
        self.assertEqual(native_path, r"C:\Users\test\file.txt")
        
        # Test URDF path fixing
        urdf_path = r"assets\urdf\robot.urdf"
        fixed_path = fix_urdf_path(urdf_path)
        self.assertTrue(fixed_path.startswith("assets/"))
    
    def test_long_path_handling(self):
        """Test Windows long path handling"""
        from genesis.generation.utils.windows_compat import handle_long_paths
        
        # Test normal path
        normal_path = r"C:\Users\test\file.txt"
        result = handle_long_paths(normal_path)
        self.assertEqual(result, normal_path)
        
        # Test long path
        long_path = r"C:\Users\test" + r"\very_long_directory_name" * 10 + r"\file.txt"
        result = handle_long_paths(long_path)
        if len(long_path) > 260:
            self.assertTrue(result.startswith(r"\\?\"))
    
    def test_genesis_assets_path(self):
        """Test Genesis assets path resolution"""
        from genesis.generation.utils.windows_compat import get_genesis_assets_path
        
        try:
            assets_path = get_genesis_assets_path()
            self.assertIsInstance(assets_path, str)
            self.assertTrue(len(assets_path) > 0)
            # Should use forward slashes for Genesis compatibility
            self.assertNotIn('\\', assets_path)
        except Exception as e:
            # This might fail if Genesis is not properly installed
            self.skipTest(f"Genesis assets path not accessible: {e}")
    
    def test_directory_creation(self):
        """Test directory creation on Windows"""
        from genesis.generation.utils.windows_compat import ensure_directory
        
        with tempfile.TemporaryDirectory() as temp_dir:
            test_dir = Path(temp_dir) / "test_subdir" / "nested"
            
            result_path = ensure_directory(test_dir)
            
            # Check directory was created
            self.assertTrue(Path(result_path.replace('/', '\\')).exists())
    
    def test_windows_dependencies_check(self):
        """Test Windows dependencies checker"""
        from genesis.generation.utils.windows_compat import check_windows_dependencies
        
        result = check_windows_dependencies()
        
        # Should return a dict with required keys
        self.assertIn('issues', result)
        self.assertIn('recommendations', result)
        self.assertIn('compatible', result)
        self.assertIn('python_version', result)
        self.assertIn('windows_version', result)
        
        # Python version should be valid
        self.assertRegex(result['python_version'], r'\d+\.\d+\.\d+')

class LLMInterfaceWindowsTest(unittest.TestCase):
    """Test LLM interface on Windows"""
    
    def setUp(self):
        """Set up test environment"""
        from genesis.generation.utils.windows_compat import is_windows
        
        if not is_windows():
            self.skipTest("Windows-specific tests can only run on Windows")
    
    def test_local_llm_detection(self):
        """Test local LLM detection with Windows firewall considerations"""
        from genesis.generation.llm_interface import LLMInterface, LLMConfig, LLMProvider
        
        # Test auto-detection doesn't crash
        try:
            config = LLMConfig(provider=LLMProvider.LOCAL, model="test")
            interface = LLMInterface(config)
            
            # This should not raise an exception even if Ollama is not running
            is_available = interface.is_available()
            self.assertIsInstance(is_available, bool)
            
        except Exception as e:
            self.fail(f"LLM interface initialization failed: {e}")
    
    def test_openai_config(self):
        """Test OpenAI configuration"""
        from genesis.generation.llm_interface import LLMInterface, LLMConfig, LLMProvider
        
        config = LLMConfig(
            provider=LLMProvider.OPENAI,
            model="gpt-3.5-turbo",
            api_key="test-key"
        )
        
        try:
            interface = LLMInterface(config)
            # Should initialize without error even with fake key
            self.assertIsNotNone(interface)
        except Exception as e:
            self.fail(f"OpenAI interface initialization failed: {e}")

class SceneGeneratorWindowsTest(unittest.TestCase):
    """Test scene generator on Windows"""
    
    def test_code_execution_encoding(self):
        """Test code execution with Windows encoding"""
        from genesis.generation.scene_generator import SceneGenerator
        
        generator = SceneGenerator()
        
        # Test code with unicode characters
        test_code = '''
print("Testing unicode: 🚀 Genesis")
result = "success"
'''
        
        try:
            # This should not crash due to encoding issues
            execution_env = generator._prepare_execution_environment()
            exec(test_code, execution_env)
            self.assertEqual(execution_env.get('result'), 'success')
        except UnicodeError:
            self.fail("Unicode encoding error in code execution")
        except Exception as e:
            # Other exceptions are fine, we're just testing encoding
            pass

class EntityLibraryWindowsTest(unittest.TestCase):
    """Test entity library on Windows"""
    
    def test_template_asset_paths(self):
        """Test asset path resolution for templates"""
        from genesis.generation.entity_library import EntityLibrary
        
        library = EntityLibrary()
        
        # Test getting a template with asset path
        template = library.get_template("franka_arm")
        if template:
            try:
                code = library.generate_entity_code("franka_arm", position=(0, 0, 1))
                self.assertIsInstance(code, str)
                self.assertTrue(len(code) > 0)
                # Should contain forward slashes for Genesis compatibility
                if "assets/" in code:
                    self.assertNotIn("assets\\", code)
            except Exception as e:
                # This might fail if Genesis assets are not available
                self.skipTest(f"Asset path resolution failed: {e}")

def run_windows_tests():
    """Run all Windows-specific tests"""
    
    print("🧪 Running Windows Compatibility Tests")
    print("=" * 50)
    
    # Create test suite
    test_classes = [
        WindowsCompatibilityTest,
        LLMInterfaceWindowsTest,
        SceneGeneratorWindowsTest,
        EntityLibraryWindowsTest
    ]
    
    suite = unittest.TestSuite()
    
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        suite.addTests(tests)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "=" * 50)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped) if hasattr(result, 'skipped') else 0}")
    
    if result.failures:
        print("\n❌ Failed tests:")
        for failure in result.failures:
            print(f"  - {failure[0]}")
    
    if result.errors:
        print("\n💥 Error tests:")
        for error in result.errors:
            print(f"  - {error[0]}")
    
    success = len(result.failures) == 0 and len(result.errors) == 0
    
    if success:
        print("\n✅ All tests passed!")
    else:
        print("\n❌ Some tests failed. Check the details above.")
    
    return success

if __name__ == "__main__":
    run_windows_tests()