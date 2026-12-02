-- Compatible v2 schema: execution_logs.performed_exercises accepts legacy uniform sets and explicit per-set JSON. No existing tables are replaced.
CREATE TABLE IF NOT EXISTS plans(id TEXT PRIMARY KEY,title TEXT NOT NULL,start_date TEXT NOT NULL,end_date TEXT NOT NULL,goal TEXT NOT NULL,priority TEXT NOT NULL,success_criteria TEXT NOT NULL,estimated_minutes INTEGER NOT NULL CHECK(estimated_minutes>=0),source_reflection_id TEXT REFERENCES reflections(id),improvement TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS plan_revisions(id TEXT PRIMARY KEY,plan_id TEXT NOT NULL REFERENCES plans(id),snapshot TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS todos(id TEXT PRIMARY KEY,plan_id TEXT NOT NULL REFERENCES plans(id),title TEXT NOT NULL,scheduled_date TEXT NOT NULL,due_date TEXT NOT NULL,body_part TEXT NOT NULL,priority TEXT NOT NULL,tags TEXT NOT NULL,estimated_minutes INTEGER NOT NULL CHECK(estimated_minutes>=0),status TEXT NOT NULL CHECK(status IN ('active','completed')),created_at TEXT NOT NULL,updated_at TEXT NOT NULL,deleted_at TEXT,completion_cycle INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS workout_exercises(id TEXT PRIMARY KEY,todo_id TEXT NOT NULL REFERENCES todos(id),name TEXT NOT NULL,weight REAL NOT NULL CHECK(weight>=0),reps INTEGER NOT NULL CHECK(reps>=0),sets INTEGER NOT NULL CHECK(sets>=0));
CREATE TABLE IF NOT EXISTS execution_logs(id TEXT PRIMARY KEY,todo_id TEXT NOT NULL REFERENCES todos(id),started_at TEXT NOT NULL,ended_at TEXT NOT NULL,actual_minutes REAL NOT NULL CHECK(actual_minutes>=0),content TEXT NOT NULL,blocker TEXT NOT NULL,created_at TEXT NOT NULL,performed_exercises TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS completion_records(id TEXT PRIMARY KEY,todo_id TEXT NOT NULL REFERENCES todos(id),cycle INTEGER NOT NULL,request_key TEXT NOT NULL UNIQUE,created_at TEXT NOT NULL,UNIQUE(todo_id,cycle));
CREATE TABLE IF NOT EXISTS reflections(id TEXT PRIMARY KEY,plan_id TEXT NOT NULL REFERENCES plans(id),start_date TEXT NOT NULL,end_date TEXT NOT NULL,improvement TEXT NOT NULL,note TEXT NOT NULL,created_at TEXT NOT NULL);

-- Soft-deleted plans retain every linked record for restoration and provenance.
CREATE TABLE IF NOT EXISTS plan_trash(plan_id TEXT PRIMARY KEY REFERENCES plans(id),deleted_at TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS workout_schedule(todo_id TEXT PRIMARY KEY REFERENCES todos(id),scheduled_time TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS meals(id TEXT PRIMARY KEY,record_date TEXT NOT NULL,meal_type TEXT NOT NULL,food TEXT NOT NULL,calories REAL,protein REAL,carbs REAL,fat REAL,note TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS body_metrics(id TEXT PRIMARY KEY,record_date TEXT NOT NULL UNIQUE,height REAL,weight REAL,muscle REAL,note TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fitness_goals(id TEXT PRIMARY KEY,purpose TEXT NOT NULL,start_date TEXT NOT NULL,end_date TEXT NOT NULL,target_weight REAL,target_muscle REAL,note TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS companion_profile(id INTEGER PRIMARY KEY CHECK(id=1),species TEXT NOT NULL CHECK(species IN ('bear','hamster','tiger')),nickname TEXT NOT NULL,effects_enabled INTEGER NOT NULL CHECK(effects_enabled IN (0,1)),updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS companion_rewards(reward_key TEXT PRIMARY KEY,kind TEXT NOT NULL,source_id TEXT NOT NULL,xp INTEGER NOT NULL CHECK(xp>=0),created_at TEXT NOT NULL);
