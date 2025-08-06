#!/usr/bin/env python3
"""
Test web interface for Genesis Enhancement System
Minimal Flask app to demonstrate the UI concepts
"""

import json
import time
import threading
from datetime import datetime

try:
    from flask import Flask, render_template_string, request, jsonify
    from flask_socketio import SocketIO, emit
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False

# Import our mock engine
from demo_enhancements import MockGenerativeEngine

# HTML template for the web interface
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Genesis Generative Engine - Enhanced</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        .generation-card { margin-bottom: 20px; }
        .progress-stage { font-size: 0.9em; color: #666; } 
        .template-card { cursor: pointer; transition: transform 0.2s; }
        .template-card:hover { transform: translateY(-2px); }
        .scene-preview { background: #f8f9fa; min-height: 300px; border-radius: 8px; }
        .description-input { min-height: 100px; }
        .metrics-card { background: linear-gradient(45deg, #007bff, #6610f2); color: white; }
    </style>
</head>
<body>
    <nav class="navbar navbar-dark bg-primary">
        <div class="container-fluid">
            <span class="navbar-brand mb-0 h1">Genesis Generative Engine - Enhanced</span>
            <span class="navbar-text">AI-Powered Simulation Generation</span>
        </div>
    </nav>

    <div class="container-fluid mt-3">
        <div class="row">
            <!-- Sidebar -->
            <div class="col-md-3">
                <div class="card">
                    <div class="card-header">
                        <h5>Quick Templates</h5>
                    </div>
                    <div class="card-body">
                        <div class="template-card card p-2 mb-2" onclick="useTemplate('robot')">
                            <strong>Robot Simulation</strong><br>
                            <small>Robotic arm with object manipulation</small>
                        </div>
                        <div class="template-card card p-2 mb-2" onclick="useTemplate('fluid')">
                            <strong>Fluid Dynamics</strong><br>
                            <small>Water pouring with realistic physics</small>
                        </div>
                        <div class="template-card card p-2 mb-2" onclick="useTemplate('cloth')">
                            <strong>Soft Body Physics</strong><br>
                            <small>Cloth falling and draping</small>
                        </div>
                    </div>
                </div>

                <!-- Performance Metrics -->
                <div class="card mt-3 metrics-card">
                    <div class="card-header">
                        <h6>Performance Metrics</h6>
                    </div>
                    <div class="card-body">
                        <div>Cache Hit Rate: <strong id="cacheHitRate">0%</strong></div>
                        <div>Total Generations: <strong id="totalGens">0</strong></div>
                        <div>Avg Time: <strong id="avgTime">0s</strong></div>
                    </div>
                </div>
            </div>

            <!-- Main Content -->
            <div class="col-md-9">
                <div class="row">
                    <!-- Input Area -->
                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-header">
                                <h5>Describe Your Simulation</h5>
                            </div>
                            <div class="card-body">
                                <textarea id="descriptionInput" class="form-control description-input" 
                                         placeholder="Describe your simulation...&#10;&#10;Examples:&#10;- A robot arm sorting colored blocks&#10;- Water flowing through a funnel&#10;- Cloth falling onto furniture"></textarea>
                                
                                <div class="mt-3">
                                    <button id="generateBtn" class="btn btn-primary" onclick="generateSimulation()">
                                        Generate Simulation
                                    </button>
                                    <button class="btn btn-secondary ms-2" onclick="clearInput()">
                                        Clear
                                    </button>
                                </div>

                                <!-- AI Suggestions -->
                                <div id="suggestions" class="mt-3"></div>
                            </div>
                        </div>

                        <!-- Generation History -->
                        <div class="card mt-3">
                            <div class="card-header">
                                <h6>Recent Generations</h6>
                            </div>
                            <div class="card-body">
                                <div id="history"></div>
                            </div>
                        </div>
                    </div>

                    <!-- Preview Area -->
                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-header">
                                <h5>Preview & Results</h5>
                            </div>
                            <div class="card-body">
                                <div id="scenePreview" class="scene-preview d-flex align-items-center justify-content-center">
                                    <div class="text-muted text-center">
                                        <i class="fas fa-cube fa-3x mb-3"></i>
                                        <div>Your simulation will appear here</div>
                                        <div><small>Try the templates to get started!</small></div>
                                    </div>
                                </div>

                                <!-- Progress -->
                                <div id="progressSection" class="mt-3" style="display: none;">
                                    <div class="d-flex justify-content-between">
                                        <span>Generating...</span>
                                        <span id="progressPercent">0%</span>
                                    </div>
                                    <div class="progress mb-2">
                                        <div id="progressBar" class="progress-bar" style="width: 0%"></div>
                                    </div>
                                    <div id="progressStage" class="progress-stage">Initializing...</div>
                                </div>

                                <!-- Results -->
                                <div id="resultsSection" class="mt-3"></div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/js/all.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.0.1/socket.io.js"></script>
    
    <script>
        const socket = io();
        let metrics = { cacheHits: 0, totalRequests: 0, totalTime: 0 };

        const templates = {
            'robot': 'A robotic arm picking up colored cubes from a conveyor belt and sorting them by color into different containers',
            'fluid': 'Water pouring from a pitcher into a glass container with realistic splash effects and surface tension',
            'cloth': 'A large piece of fabric falling from height and naturally draping over furniture with realistic wrinkles'
        };

        function useTemplate(templateId) {
            document.getElementById('descriptionInput').value = templates[templateId];
            showSuggestions(templateId);
        }

        function showSuggestions(type) {
            const suggestions = {
                'robot': ['Add collision detection', 'Include gripper physics', 'Add conveyor belt motion'],
                'fluid': ['Increase viscosity', 'Add container interactions', 'Include splash particles'],
                'cloth': ['Add wind effects', 'Modify fabric stiffness', 'Include friction with surfaces']
            };

            const suggestionsDiv = document.getElementById('suggestions');
            if (suggestions[type]) {
                suggestionsDiv.innerHTML = '<strong>AI Suggestions:</strong><br>' + 
                    suggestions[type].map(s => `<span class="badge bg-light text-dark me-1">${s}</span>`).join('');
            }
        }

        function generateSimulation() {
            const description = document.getElementById('descriptionInput').value.trim();
            if (!description) {
                alert('Please enter a description');
                return;
            }

            document.getElementById('generateBtn').disabled = true;
            document.getElementById('progressSection').style.display = 'block';
            document.getElementById('resultsSection').innerHTML = '';

            socket.emit('start_generation', { description: description });
        }

        function clearInput() {
            document.getElementById('descriptionInput').value = '';
            document.getElementById('suggestions').innerHTML = '';
            document.getElementById('resultsSection').innerHTML = '';
            document.getElementById('progressSection').style.display = 'none';
        }

        // Socket event handlers
        socket.on('generation_progress', function(data) {
            document.getElementById('progressBar').style.width = data.progress + '%';
            document.getElementById('progressPercent').textContent = data.progress + '%';
            document.getElementById('progressStage').textContent = data.stage;
        });

        socket.on('generation_complete', function(data) {
            document.getElementById('generateBtn').disabled = false;
            document.getElementById('progressSection').style.display = 'none';
            
            // Update metrics
            metrics.totalRequests++;
            metrics.totalTime += parseFloat(data.generation_time);
            if (data.cache_hit) metrics.cacheHits++;
            updateMetricsDisplay();

            // Show results
            const resultHtml = `
                <div class="alert alert-success">
                    <strong>Generation Complete!</strong><br>
                    Time: ${data.generation_time}s | 
                    Entities: ${data.entities} | 
                    Physics: ${data.physics_types.join(', ')}
                    ${data.cache_hit ? '<br><span class="badge bg-info">Cache Hit - Super Fast!</span>' : ''}
                </div>
                <div class="mt-2">
                    <button class="btn btn-sm btn-outline-primary" onclick="viewCode()">
                        View Generated Code
                    </button>
                    <button class="btn btn-sm btn-outline-success" onclick="downloadScene()">
                        Download Scene
                    </button>
                </div>
            `;
            document.getElementById('resultsSection').innerHTML = resultHtml;

            // Add to history
            addToHistory(data.description, data.generation_time, data.cache_hit);

            // Update preview
            updatePreview(data);
        });

        socket.on('generation_error', function(data) {
            document.getElementById('generateBtn').disabled = false;
            document.getElementById('progressSection').style.display = 'none';
            document.getElementById('resultsSection').innerHTML = `
                <div class="alert alert-danger">
                    <strong>Generation Failed:</strong> ${data.error}
                </div>
            `;
        });

        function updateMetricsDisplay() {
            document.getElementById('cacheHitRate').textContent = 
                Math.round((metrics.cacheHits / metrics.totalRequests) * 100) + '%';
            document.getElementById('totalGens').textContent = metrics.totalRequests;
            document.getElementById('avgTime').textContent = 
                (metrics.totalTime / metrics.totalRequests).toFixed(1) + 's';
        }

        function addToHistory(description, time, cacheHit) {
            const historyDiv = document.getElementById('history');
            const entry = document.createElement('div');
            entry.className = 'small mb-2 p-2 border-start border-primary';
            entry.innerHTML = `
                <div>${description.substring(0, 40)}...</div>
                <div class="text-muted">${time}s ${cacheHit ? '(cached)' : ''}</div>
            `;
            historyDiv.insertBefore(entry, historyDiv.firstChild);
            
            // Keep only last 5 entries
            while (historyDiv.children.length > 5) {
                historyDiv.removeChild(historyDiv.lastChild);
            }
        }

        function updatePreview(data) {
            document.getElementById('scenePreview').innerHTML = `
                <div class="text-center">
                    <div class="mb-3">
                        <i class="fas fa-check-circle fa-3x text-success"></i>
                    </div>
                    <div><strong>Simulation Generated Successfully</strong></div>
                    <div class="text-muted">
                        ${data.entities} entities with ${data.physics_types.join(', ')} physics
                    </div>
                    <div class="mt-3">
                        <div class="badge bg-primary me-1">${data.physics_types[0]}</div>
                        <div class="badge bg-secondary me-1">${data.entities} objects</div>
                        <div class="badge bg-success">${data.generation_time}s</div>
                    </div>
                </div>
            `;
        }

        function viewCode() {
            alert('Generated code would be displayed in a new window with syntax highlighting');
        }

        function downloadScene() {
            alert('Scene would be downloaded as a .py file with the complete Genesis simulation code');
        }

        // Initialize
        socket.on('connect', function() {
            console.log('Connected to Genesis Enhancement System');
        });
    </script>
</body>
</html>
"""

def create_test_app():
    """Create Flask app for testing the web interface"""
    if not FLASK_AVAILABLE:
        print("Flask not available - install with: pip install flask flask-socketio")
        return None
    
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'genesis-test-key'
    socketio = SocketIO(app, cors_allowed_origins="*")
    
    # Create mock engine
    engine = MockGenerativeEngine()
    
    @app.route('/')
    def index():
        return render_template_string(HTML_TEMPLATE)
    
    @socketio.on('start_generation')
    def handle_generation(data):
        """Handle generation request with progress simulation"""
        description = data.get('description', '')
        
        def run_generation():
            try:
                # Simulate progress stages
                stages = [
                    ("Analyzing description", 10),
                    ("Detecting physics requirements", 25),
                    ("Checking cache", 40),
                    ("Generating code", 70),
                    ("Building scene", 90),
                    ("Finalizing", 100)
                ]
                
                for stage, progress in stages:
                    socketio.emit('generation_progress', {
                        'stage': stage,
                        'progress': progress
                    })
                    time.sleep(0.3)  # Simulate work
                
                # Generate using mock engine
                result = engine.generate_simulation(description)
                
                # Check if it was a cache hit
                cached = engine.cache.get(description)
                cache_hit = cached is not None
                
                socketio.emit('generation_complete', {
                    'description': description,
                    'generation_time': f"{result['generation_time']:.1f}",
                    'entities': result['scene_entities'],
                    'physics_types': result['physics_types'],
                    'cache_hit': cache_hit
                })
                
            except Exception as e:
                socketio.emit('generation_error', {'error': str(e)})
        
        # Run in background thread
        thread = threading.Thread(target=run_generation)
        thread.daemon = True
        thread.start()
    
    return app, socketio

def main():
    """Launch the test web interface"""
    print("Genesis Enhancement System - Web Interface Test")
    print("=" * 50)
    
    app_result = create_test_app()
    if not app_result:
        return
    
    app, socketio = app_result
    
    print("Starting web interface...")
    print("Open your browser to: http://localhost:5000")
    print("Features to test:")
    print("- Template selection")
    print("- Real-time generation progress")
    print("- Cache hit detection")
    print("- Performance metrics")
    print("- Generation history")
    print("\nPress Ctrl+C to stop")
    
    try:
        socketio.run(app, host='localhost', port=5000, debug=False)
    except KeyboardInterrupt:
        print("\nWeb interface stopped")

if __name__ == "__main__":
    main()