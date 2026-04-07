-- 数据库初始化脚本
-- 字符集设置
ALTER DATABASE gym_fitness CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    nickname VARCHAR(50) DEFAULT '',
    avatar VARCHAR(255) DEFAULT '',
    level ENUM('beginner', 'intermediate', 'advanced') DEFAULT 'beginner',
    height FLOAT DEFAULT NULL,
    weight FLOAT DEFAULT NULL,
    age INT DEFAULT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_username (username),
    INDEX idx_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 训练记录表
CREATE TABLE IF NOT EXISTS training_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    action_type ENUM('squat', 'pushup', 'plank', 'lunge') NOT NULL,
    scene ENUM('gym', 'home', 'outdoor') DEFAULT 'home',
    video_url VARCHAR(500) DEFAULT '',
    duration INT DEFAULT 0 COMMENT '训练时长(秒)',
    rep_count INT DEFAULT 0 COMMENT '动作次数',
    overall_score FLOAT DEFAULT 0.0 COMMENT '总评分 0-100',
    feedback_summary TEXT,
    detail_scores JSON,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 训练帧数据表
CREATE TABLE IF NOT EXISTS training_frames (
    id INT AUTO_INCREMENT PRIMARY KEY,
    record_id INT NOT NULL,
    frame_index INT COMMENT '帧序号',
    timestamp_ms INT COMMENT '帧时间戳(ms)',
    keypoints JSON COMMENT '33个关键点坐标',
    angles JSON COMMENT '关节角度数据',
    score FLOAT DEFAULT 0.0 COMMENT '该帧评分',
    issues JSON COMMENT '检测到的问题列表',
    INDEX idx_record_id (record_id),
    FOREIGN KEY (record_id) REFERENCES training_records(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 训练计划表
CREATE TABLE IF NOT EXISTS training_plans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    description TEXT DEFAULT '',
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 计划项表
CREATE TABLE IF NOT EXISTS plan_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    plan_id INT NOT NULL,
    day_of_week INT COMMENT '星期几 1-7',
    action_type ENUM('squat', 'pushup', 'plank', 'lunge') NOT NULL,
    target_sets INT DEFAULT 3 COMMENT '目标组数',
    target_reps INT DEFAULT 12 COMMENT '每组目标次数',
    target_duration INT DEFAULT 0 COMMENT '目标时长(秒)',
    rest_seconds INT DEFAULT 60 COMMENT '组间休息时间',
    is_completed BOOLEAN DEFAULT FALSE,
    notes TEXT DEFAULT '',
    INDEX idx_plan_id (plan_id),
    FOREIGN KEY (plan_id) REFERENCES training_plans(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
