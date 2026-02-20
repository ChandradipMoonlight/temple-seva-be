# FSM Orchestration Requirements

## Overview
For implementing Finite State Machine (FSM) orchestration in TempleSeva, you'll need the following components:

## 1. FSM Library Options

### Option A: `python-statemachine` (Recommended for FastAPI)
```python
# Lightweight, async-friendly, type-safe
python-statemachine
```

**Pros:**
- Async/await support
- Type hints
- Simple API
- Good for FastAPI

**Use Case:** Receipt processing, Task workflows, Donation approval flows

### Option B: `transitions` (More features)
```python
# More features, graph visualization
transitions
transitions[diagrams]  # For visualization
```

**Pros:**
- More features (guards, callbacks, hierarchical states)
- Graph visualization
- Event-driven

**Use Case:** Complex multi-step workflows

### Option C: `temporal-python-sdk` (Enterprise-grade)
```python
# Full workflow orchestration
temporalio
```

**Pros:**
- Full workflow orchestration
- Built-in retries, timeouts
- Durable execution
- Activity tracking

**Use Case:** Complex long-running workflows, multi-service coordination

## 2. State Persistence

### Database Schema Extensions
You'll need to add:

```python
# State transition history table
class StateTransition(SQLModel, table=True):
    id: int
    entity_type: str  # 'receipt', 'task', 'donation'
    entity_id: int
    from_state: str
    to_state: str
    triggered_by: int  # user_id
    triggered_at: datetime
    reason: Optional[str]
    metadata: Optional[dict]  # JSON
```

### State Machine Configuration Table
```python
class WorkflowDefinition(SQLModel, table=True):
    id: int
    name: str  # 'receipt_processing', 'donation_approval'
    initial_state: str
    states: dict  # JSON - all possible states
    transitions: dict  # JSON - allowed transitions
    guards: Optional[dict]  # JSON - conditions for transitions
```

## 3. Event Handling

### Event Bus (Optional but Recommended)
```python
# For event-driven state transitions
pydantic-events  # or custom event system
```

Or use your existing RabbitMQ for events:
- State change events
- Workflow events
- Notification events

## 4. Workflow Orchestration Tools (For Complex Workflows)

### Option A: Prefect (Python-native)
```python
prefect
prefect[postgres]  # For state storage
```

**Use Case:** Complex multi-step workflows, data pipelines

### Option B: Temporal (Enterprise)
```python
temporalio
```

**Use Case:** Long-running workflows, distributed systems

### Option C: Custom with Celery (Current Setup)
You can extend your current Celery setup with FSM:
- Use Celery chains for sequential steps
- Use Celery groups for parallel steps
- Add state machine on top

## 5. Required Packages (Add to requirements.txt)

### Minimal Setup (Recommended to start)
```txt
# FSM Library
python-statemachine

# State persistence (already have SQLModel)
# Event handling (use existing RabbitMQ)
```

### Advanced Setup (For complex workflows)
```txt
# FSM Library
python-statemachine
# OR
transitions

# Workflow Orchestration
prefect
# OR
temporalio

# State visualization (optional)
graphviz
pygraphviz
```

## 6. Implementation Example

### Receipt Processing FSM
```python
from statemachine import StateMachine, State

class ReceiptProcessingFSM(StateMachine):
    """Receipt processing state machine"""
    
    # States
    uploaded = State('uploaded', initial=True)
    processing = State('processing')
    validated = State('validated')
    completed = State('completed')
    failed = State('failed')
    
    # Transitions
    start_processing = uploaded.to(processing)
    validate = processing.to(validated)
    complete = validated.to(completed)
    fail = processing.to(failed) | validated.to(failed)
    retry = failed.to(processing)
    
    def on_start_processing(self):
        # Trigger OCR
        pass
    
    def on_validate(self):
        # Validate extracted data
        pass
    
    def on_complete(self):
        # Create donation record
        pass
```

## 7. Integration Points

### With Current System:
1. **Receipt Processing** - Add FSM to Receipt model
2. **Task Management** - Add FSM to Task model  
3. **Donation Approval** - New workflow (if needed)
4. **Bank Reconciliation** - Multi-step workflow
5. **Report Generation** - Complex workflow with dependencies

## 8. Monitoring & Observability

### State Transition Logging
- Log all state transitions to `audit_logs` table
- Track state history
- Monitor stuck states

### Metrics
```python
# Track state durations
- Time in each state
- Transition success/failure rates
- Average workflow completion time
```

## 9. Recommended Approach

### Phase 1: Start Simple
1. Add `python-statemachine` to requirements
2. Implement FSM for Receipt processing
3. Add state transition history table
4. Log transitions to audit_logs

### Phase 2: Expand
1. Add FSM to Task workflows
2. Implement workflow definitions table
3. Add event-driven transitions

### Phase 3: Advanced (If needed)
1. Consider Prefect or Temporal for complex workflows
2. Add workflow visualization
3. Implement workflow templates

## 10. Files to Create/Modify

### New Files:
- `app/services/fsm_service.py` - FSM management
- `app/models/workflow.py` - Workflow definitions
- `app/models/state_transition.py` - Transition history
- `app/api/workflows.py` - Workflow API endpoints

### Modify Existing:
- `app/models/receipt.py` - Add FSM integration
- `app/models/task.py` - Add FSM integration
- `app/workers/*.py` - Use FSM for state transitions
- `requirements.txt` - Add FSM library
