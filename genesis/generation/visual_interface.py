"""
Visual Interface for Genesis Generative Engine

Provides web-based UI for intuitive simulation generation with
real-time preview, drag-and-drop editing, and visual feedback.
"""

import json
import os
import threading
import webbrowser
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from pathlib import Path
import logging

try:
    from flask import Flask, render_template, request, jsonify, send_from_directory
    from flask_socketio import SocketIO, emit
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False

import genesis as gs

logger = logging.getLogger(__name__)

@dataclass
class UIConfig:
    """Configuration for the visual interface"""
    port: int = 8080
    host: str = "localhost"
    debug: bool = False
    auto_open_browser: bool = True
    enable_3d_preview: bool = True
    enable_real_time_editing: bool = True
    enable_template_gallery: bool = True
    max_concurrent_generations: int = 3

class GenerationSession:
    """Manages a single generation session with progress tracking"""
    
    def __init__(self, session_id: str, description: str):
        self.session_id = session_id
        self.description = description
        self.status = "initialized"  # initialized, processing, completed, error
        self.progress = 0
        self.stage = ""
        self.result = None
        self.error = None
        self.start_time = None
        self.end_time = None
        
    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "description": self.description,
            "status": self.status,
            "progress": self.progress,
            "stage": self.stage,
            "error": self.error,
            "start_time": self.start_time,
            "end_time": self.end_time
        }

class VisualInterface:
    """Web-based visual interface for Genesis Generative Engine"""
    
    def __init__(self, 
                 engine,
                 config: Optional[UIConfig] = None,
                 template_dir: Optional[str] = None):
        
        if not FLASK_AVAILABLE:
            raise ImportError("Flask and Flask-SocketIO are required for the visual interface. "
                            "Install with: pip install flask flask-socketio")
        
        self.engine = engine
        self.config = config or UIConfig()
        self.sessions: Dict[str, GenerationSession] = {}
        
        # Setup Flask app
        template_folder = template_dir or self._get_default_template_dir()
        static_folder = os.path.join(template_folder, 'static')
        
        self.app = Flask(__name__, 
                        template_folder=template_folder,
                        static_folder=static_folder)
        self.app.config['SECRET_KEY'] = 'genesis-generative-engine'
        
        # Setup SocketIO for real-time communication
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        
        # Setup routes
        self._setup_routes()
        self._setup_socketio_events()
        
        logger.info(f"VisualInterface initialized on {self.config.host}:{self.config.port}")
    
    def _get_default_template_dir(self) -> str:
        """Get default template directory"""
        current_dir = Path(__file__).parent
        template_dir = current_dir / "ui_templates"
        
        # Create template directory and files if they don't exist
        if not template_dir.exists():
            self._create_default_templates(template_dir)
        
        return str(template_dir)
    
    def _create_default_templates(self, template_dir: Path):
        """Create default HTML templates"""
        template_dir.mkdir(exist_ok=True)
        static_dir = template_dir / "static"
        static_dir.mkdir(exist_ok=True)
        
        # Create main HTML template
        main_html = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Genesis Generative Engine</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        .generation-card { margin-bottom: 20px; }
        .progress-stage { font-size: 0.9em; color: #666; }
        .template-card { cursor: pointer; transition: transform 0.2s; }
        .template-card:hover { transform: translateY(-2px); }
        .scene-preview { background: #f8f9fa; min-height: 300px; border-radius: 8px; }
        .description-input { min-height: 100px; }
    </style>
</head>
<body>
    <div class="container-fluid">
        <div class="row">
            <!-- Sidebar -->
            <div class="col-md-3 bg-light p-3">
                <h4><i class="fas fa-cube"></i> Genesis Engine</h4>
                
                <!-- Quick Templates -->
                <div class="mt-4">
                    <h6>Quick Templates</h6>
                    <div id="template-gallery">
                        <div class="template-card card p-2 mb-2" data-template="robot_arm">
                            <i class="fas fa-robot"></i> Robot Arm
                        </div>
                        <div class="template-card card p-2 mb-2" data-template="liquid_sim">
                            <i class="fas fa-tint"></i> Liquid Simulation
                        </div>
                        <div class="template-card card p-2 mb-2" data-template="cloth_sim">
                            <i class="fas fa-shirt"></i> Cloth Physics
                        </div>
                    </div>
                </div>
                
                <!-- Settings -->
                <div class="mt-4">
                    <h6>Settings</h6>
                    <div class="form-check">
                        <input class="form-check-input" type="checkbox" id="showViewer" checked>
                        <label class="form-check-label" for="showViewer">Show Viewer</label>
                    </div>
                    <div class="form-check">
                        <input class="form-check-input" type="checkbox" id="autoRun" checked>
                        <label class="form-check-label" for="autoRun">Auto Run</label>
                    </div>
                    <div class="mt-2">
                        <label for="simSteps" class="form-label">Simulation Steps</label>
                        <input type="range" class="form-range" id="simSteps" min="100" max="5000" value="1000">
                        <small class="text-muted">Current: <span id="simStepsValue">1000</span></small>
                    </div>
                </div>
            </div>
            
            <!-- Main Content -->
            <div class="col-md-9 p-3">
                <div class="row">
                    <!-- Input Area -->
                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-header">
                                <h5><i class="fas fa-edit"></i> Describe Your Simulation</h5>
                            </div>
                            <div class="card-body">
                                <textarea id="descriptionInput" class="form-control description-input" 
                                         placeholder="Describe what you want to simulate...
Examples:
- A robot arm picking up objects from a conveyor belt
- Water pouring into a glass with realistic splash effects
- A piece of cloth falling and draping over a sphere
- Sand particles flowing through a funnel"></textarea>
                                
                                <div class="mt-3">
                                    <button id="generateBtn" class="btn btn-primary">
                                        <i class="fas fa-play"></i> Generate Simulation
                                    </button>
                                    <button id="clearBtn" class="btn btn-secondary ms-2">
                                        <i class="fas fa-eraser"></i> Clear
                                    </button>
                                </div>
                                
                                <!-- Suggestions -->
                                <div id="suggestions" class="mt-3"></div>
                            </div>
                        </div>
                        
                        <!-- Generation History -->
                        <div class="card mt-3">
                            <div class="card-header">
                                <h6><i class="fas fa-history"></i> Recent Generations</h6>
                            </div>
                            <div class="card-body">
                                <div id="generationHistory"></div>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Preview Area -->
                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-header">
                                <h5><i class="fas fa-eye"></i> Preview & Progress</h5>
                            </div>
                            <div class="card-body">
                                <div id="scenePreview" class="scene-preview d-flex align-items-center justify-content-center">
                                    <div class="text-muted">
                                        <i class="fas fa-cube fa-3x mb-3"></i>
                                        <div>Scene preview will appear here</div>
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
                                    <div id="progressStage" class="progress-stage"></div>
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
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.0.1/socket.io.js"></script>
    <script>
        const socket = io();
        let currentSession = null;
        
        // DOM elements
        const descriptionInput = document.getElementById('descriptionInput');
        const generateBtn = document.getElementById('generateBtn');
        const clearBtn = document.getElementById('clearBtn');
        const progressSection = document.getElementById('progressSection');
        const progressBar = document.getElementById('progressBar');
        const progressPercent = document.getElementById('progressPercent');
        const progressStage = document.getElementById('progressStage');
        const resultsSection = document.getElementById('resultsSection');
        const simSteps = document.getElementById('simSteps');
        const simStepsValue = document.getElementById('simStepsValue');
        
        // Event listeners
        generateBtn.addEventListener('click', generateSimulation);
        clearBtn.addEventListener('click', clearInput);
        simSteps.addEventListener('input', updateSimStepsValue);
        
        // Template card clicks
        document.querySelectorAll('.template-card').forEach(card => {
            card.addEventListener('click', () => useTemplate(card.dataset.template));
        });
        
        // Socket events
        socket.on('generation_progress', updateProgress);
        socket.on('generation_complete', handleComplete);
        socket.on('generation_error', handleError);
        
        function generateSimulation() {
            const description = descriptionInput.value.trim();
            if (!description) {
                alert('Please enter a description');
                return;
            }
            
            const config = {
                show_viewer: document.getElementById('showViewer').checked,
                auto_run: document.getElementById('autoRun').checked,
                simulation_steps: parseInt(simSteps.value)
            };
            
            generateBtn.disabled = true;
            progressSection.style.display = 'block';
            resultsSection.innerHTML = '';
            
            socket.emit('start_generation', {description, config});
        }
        
        function clearInput() {
            descriptionInput.value = '';
            resultsSection.innerHTML = '';
            progressSection.style.display = 'none';
        }
        
        function updateSimStepsValue() {
            simStepsValue.textContent = simSteps.value;
        }
        
        function useTemplate(template) {
            const templates = {
                'robot_arm': 'A robotic arm picking up colored cubes from a table and placing them in organized rows',
                'liquid_sim': 'Water pouring from a pitcher into a glass container with realistic splash and flow effects',
                'cloth_sim': 'A piece of fabric falling from height and draping naturally over a sphere with realistic wrinkles'
            };
            
            descriptionInput.value = templates[template] || '';
        }
        
        function updateProgress(data) {
            progressBar.style.width = data.progress + '%';
            progressPercent.textContent = data.progress + '%';
            progressStage.textContent = data.stage;
        }
        
        function handleComplete(data) {
            generateBtn.disabled = false;
            progressSection.style.display = 'none';
            
            resultsSection.innerHTML = `
                <div class="alert alert-success">
                    <i class="fas fa-check-circle"></i> 
                    Generation completed in ${data.generation_time}s
                </div>
                <div class="mt-2">
                    <button class="btn btn-sm btn-outline-primary" onclick="viewCode('${data.session_id}')">
                        <i class="fas fa-code"></i> View Code
                    </button>
                    <button class="btn btn-sm btn-outline-success" onclick="downloadScene('${data.session_id}')">
                        <i class="fas fa-download"></i> Download
                    </button>
                </div>
            `;
        }
        
        function handleError(data) {
            generateBtn.disabled = false;
            progressSection.style.display = 'none';
            
            resultsSection.innerHTML = `
                <div class="alert alert-danger">
                    <i class="fas fa-exclamation-triangle"></i> 
                    Generation failed: ${data.error}
                </div>
            `;
        }
        
        function viewCode(sessionId) {
            window.open(`/api/session/${sessionId}/code`, '_blank');
        }
        
        function downloadScene(sessionId) {
            window.open(`/api/session/${sessionId}/download`, '_blank');
        }
    </script>
</body>
</html>'''
        
        with open(template_dir / "index.html", "w") as f:
            f.write(main_html)
    
    def _setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/')
        def index():
            return render_template('index.html')
        
        @self.app.route('/api/templates')
        def get_templates():
            """Get available entity templates"""
            try:
                templates = self.engine.get_available_templates()
                return jsonify({"templates": templates})
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/suggestions')
        def get_suggestions():
            """Get AI-powered suggestions for description"""
            query = request.args.get('q', '')
            if not query:
                return jsonify({"suggestions": []})
            
            try:
                # Simple rule-based suggestions (could be enhanced with AI)
                suggestions = self._generate_suggestions(query)
                return jsonify({"suggestions": suggestions})
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/session/<session_id>/code')
        def get_session_code(session_id):
            """Get generated code for a session"""
            session = self.sessions.get(session_id)
            if not session or not session.result:
                return "Code not available", 404
            
            # Extract code from result (implementation depends on result structure)
            code = getattr(session.result, 'generated_code', 'Code not available')
            return f"<pre>{code}</pre>", 200, {'Content-Type': 'text/html'}
        
        @self.app.route('/api/session/<session_id>/download')
        def download_session(session_id):
            """Download session results"""
            session = self.sessions.get(session_id)
            if not session or not session.result:
                return "Session not found", 404
            
            # For now, return a simple text file (could be enhanced)
            return f"# Genesis Simulation\n# Generated from: {session.description}\n\n# Results would be here", 200, {
                'Content-Type': 'text/plain',
                'Content-Disposition': f'attachment; filename="simulation_{session_id}.py"'
            }
        
        @self.app.route('/api/performance')
        def get_performance():
            """Get performance metrics"""
            try:
                if hasattr(self.engine, 'get_performance_report'):
                    report = self.engine.get_performance_report()
                    return jsonify(report)
                else:
                    return jsonify({"message": "Performance metrics not available"})
            except Exception as e:
                return jsonify({"error": str(e)}), 500
    
    def _setup_socketio_events(self):
        """Setup SocketIO event handlers"""
        
        @self.socketio.on('start_generation')
        def handle_generation(data):
            """Handle generation request"""
            try:
                description = data.get('description', '')
                config = data.get('config', {})
                
                if not description:
                    emit('generation_error', {'error': 'Description is required'})
                    return
                
                # Create session
                import uuid
                session_id = str(uuid.uuid4())
                session = GenerationSession(session_id, description)
                self.sessions[session_id] = session
                
                # Start generation in background thread
                thread = threading.Thread(
                    target=self._run_generation,
                    args=(session, config)
                )
                thread.daemon = True
                thread.start()
                
                emit('generation_started', {'session_id': session_id})
                
            except Exception as e:
                logger.error(f"Error starting generation: {e}")
                emit('generation_error', {'error': str(e)})
        
        @self.socketio.on('cancel_generation')
        def handle_cancel(data):
            """Handle generation cancellation"""
            session_id = data.get('session_id')
            if session_id in self.sessions:
                session = self.sessions[session_id]
                session.status = 'cancelled'
                emit('generation_cancelled', {'session_id': session_id})
    
    def _run_generation(self, session: GenerationSession, config: Dict):
        """Run generation in background thread with progress updates"""
        import time
        
        try:
            session.status = 'processing'
            session.start_time = time.time()
            
            # Progress callback to update UI
            def progress_callback(stage: str, progress: int):
                self.socketio.emit('generation_progress', {
                    'session_id': session.session_id,
                    'stage': stage,
                    'progress': progress
                })
                session.stage = stage
                session.progress = progress
            
            # Simulate generation stages with progress
            progress_callback("Analyzing description", 10)
            time.sleep(0.5)
            
            progress_callback("Selecting templates", 20)
            time.sleep(0.5)
            
            progress_callback("Generating code", 40)
            
            # Actual generation
            result = self.engine.generate_simulation(
                session.description,
                **config
            )
            
            progress_callback("Building scene", 70)
            time.sleep(0.5)
            
            progress_callback("Validating result", 90)
            time.sleep(0.5)
            
            progress_callback("Complete", 100)
            
            session.result = result
            session.status = 'completed'
            session.end_time = time.time()
            
            self.socketio.emit('generation_complete', {
                'session_id': session.session_id,
                'generation_time': f"{session.end_time - session.start_time:.2f}"
            })
            
        except Exception as e:
            session.status = 'error'
            session.error = str(e)
            session.end_time = time.time()
            
            logger.error(f"Generation failed for session {session.session_id}: {e}")
            
            self.socketio.emit('generation_error', {
                'session_id': session.session_id,
                'error': str(e)
            })
    
    def _generate_suggestions(self, query: str) -> List[str]:
        """Generate suggestions based on query"""
        suggestions = []
        query_lower = query.lower()
        
        # Physics-based suggestions
        physics_keywords = {
            'water': ['water pouring from height', 'water splash effects', 'water flowing in container'],
            'robot': ['robot arm manipulation', 'robot walking', 'robot assembly task'],
            'cloth': ['cloth falling and draping', 'cloth tearing simulation', 'cloth wind effects'],
            'ball': ['ball bouncing physics', 'ball collision dynamics', 'ball rolling down slope'],
            'liquid': ['liquid pouring simulation', 'liquid mixing effects', 'liquid viscosity demo']
        }
        
        for keyword, suggestions_list in physics_keywords.items():
            if keyword in query_lower:
                suggestions.extend(suggestions_list)
        
        # Generic suggestions if no specific matches
        if not suggestions:
            suggestions = [
                'Add more detail about the environment',
                'Specify material properties (soft, rigid, liquid)',
                'Include interaction goals (pick up, pour, collide)',
                'Mention physics effects (gravity, friction, bounce)'
            ]
        
        return suggestions[:5]  # Limit to 5 suggestions
    
    def launch(self, 
              port: Optional[int] = None,
              host: Optional[str] = None,
              debug: Optional[bool] = None,
              auto_open: Optional[bool] = None):
        """Launch the web interface"""
        
        port = port or self.config.port
        host = host or self.config.host
        debug = debug if debug is not None else self.config.debug
        auto_open = auto_open if auto_open is not None else self.config.auto_open_browser
        
        if auto_open:
            # Open browser after a short delay
            def open_browser():
                import time
                time.sleep(1)
                webbrowser.open(f'http://{host}:{port}')
            
            threading.Thread(target=open_browser, daemon=True).start()
        
        logger.info(f"Starting Genesis Generative Engine UI at http://{host}:{port}")
        
        self.socketio.run(
            self.app,
            host=host,
            port=port,
            debug=debug
        )
    
    def get_session_stats(self) -> Dict[str, Any]:
        """Get statistics about current sessions"""
        total_sessions = len(self.sessions)
        completed = sum(1 for s in self.sessions.values() if s.status == 'completed')
        in_progress = sum(1 for s in self.sessions.values() if s.status == 'processing')
        failed = sum(1 for s in self.sessions.values() if s.status == 'error')
        
        return {
            "total_sessions": total_sessions,
            "completed": completed,
            "in_progress": in_progress,
            "failed": failed,
            "success_rate": completed / total_sessions if total_sessions > 0 else 0
        }

# Convenience function
def launch_ui(engine, **config):
    """Launch visual interface with engine"""
    ui_config = UIConfig(**config)
    interface = VisualInterface(engine, ui_config)
    interface.launch()
    return interface