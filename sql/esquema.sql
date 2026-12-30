-- Esquema completo de GTD App para instalaciones nuevas (MariaDB / MySQL, utf8mb4).
-- Incluye todas las migraciones de migrations/ y las marca como aplicadas en schema_migrations.
-- No borra nada: usa CREATE TABLE IF NOT EXISTS.
--
-- Regenerar tras aplicar una migración nueva (estructura de la BD, sin datos):
--   mariadb-dump --no-data --compact --skip-add-drop-table --skip-triggers gtd
--   y después: quitar AUTO_INCREMENT=N, usar CREATE TABLE IF NOT EXISTS y añadir la versión abajo.
--   Los triggers se copian de la constante TRIGGERS de su migración (entre DELIMITER ;;), sin DEFINER.
-- tests/test_schema_sql.py comprueba que este archivo está al día.

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS=0;

CREATE TABLE IF NOT EXISTS `TagsType` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(80) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_tags_type_name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `api_tokens` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) NOT NULL,
  `device_name` varchar(100) NOT NULL,
  `token` char(36) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `last_used_at` datetime DEFAULT NULL,
  `active` tinyint(1) NOT NULL DEFAULT 1,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_token` (`token`),
  KEY `idx_user_id` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `auth_login_attempts` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `ip` varchar(64) NOT NULL,
  `success` tinyint(1) NOT NULL,
  `totp_counter` bigint(20) DEFAULT NULL,
  `user_agent` varchar(255) DEFAULT NULL,
  `created_at_utc` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_auth_attempts_time` (`created_at_utc`),
  KEY `idx_auth_attempts_ip` (`ip`,`created_at_utc`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `calendar_pending_events` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `google_event_id` varchar(255) NOT NULL,
  `google_calendar_id` varchar(500) DEFAULT NULL,
  `title` varchar(500) DEFAULT NULL,
  `due_date` date DEFAULT NULL,
  `due_time` time DEFAULT NULL,
  `notes` text DEFAULT NULL,
  `event_data` text DEFAULT NULL,
  `discovered_at` datetime NOT NULL DEFAULT current_timestamp(),
  `state` enum('pending','imported','ignored') NOT NULL DEFAULT 'pending',
  `task_id` int(11) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `google_event_id` (`google_event_id`),
  KEY `idx_cpe_state` (`state`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS `filters` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `expression` varchar(500) NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `updated_at` timestamp NULL DEFAULT NULL ON UPDATE current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_filter_name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `folders` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `parent_id` int(11) DEFAULT NULL,
  `name` varchar(255) NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_folder_parent_name` (`parent_id`,`name`),
  CONSTRAINT `fk_folders_parent` FOREIGN KEY (`parent_id`) REFERENCES `folders` (`id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `imported_calendar_events` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `google_event_id` varchar(255) NOT NULL,
  `task_id` int(11) NOT NULL,
  `imported_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `google_event_id` (`google_event_id`),
  KEY `idx_imported_calendar_events_task_id` (`task_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS `imported_emails` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `gmail_message_id` varchar(255) NOT NULL,
  `gmail_thread_id` varchar(255) DEFAULT NULL,
  `task_id` int(11) NOT NULL,
  `imported_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `gmail_message_id` (`gmail_message_id`),
  KEY `idx_imported_emails_task_id` (`task_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS `notification_reads` (
  `reminder_id` int(11) NOT NULL,
  `scheduled_at_utc` datetime NOT NULL,
  `read_at_utc` datetime NOT NULL,
  `dismissed_at_utc` datetime DEFAULT NULL,
  PRIMARY KEY (`reminder_id`,`scheduled_at_utc`),
  CONSTRAINT `fk_notification_read_reminder` FOREIGN KEY (`reminder_id`) REFERENCES `task_reminders` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `projects` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `folder_id` int(11) DEFAULT NULL,
  `name` varchar(255) NOT NULL,
  `description` text DEFAULT NULL,
  `deadline` date DEFAULT NULL,
  `archived` tinyint(1) NOT NULL DEFAULT 0,
  `archived_at` datetime DEFAULT NULL,
  `deleted_at` datetime DEFAULT NULL,
  `deleted_prev_archived` tinyint(1) NOT NULL DEFAULT 0,
  `active_name` varchar(255) GENERATED ALWAYS AS (if(`archived` = 0,`name`,NULL)) STORED,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `updated_at` timestamp NULL DEFAULT NULL,
  `auto_promote_nextaction` tinyint(1) DEFAULT NULL,
  `board_visible` tinyint(1) NOT NULL DEFAULT 0,
  `board_columns` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL CHECK (json_valid(`board_columns`)),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_project_active_name` (`active_name`),
  KEY `idx_projects_folder` (`folder_id`),
  KEY `idx_projects_archived` (`archived`),
  KEY `idx_projects_archived_at` (`archived_at`),
  KEY `idx_projects_deleted_at` (`deleted_at`),
  CONSTRAINT `fk_projects_folder` FOREIGN KEY (`folder_id`) REFERENCES `folders` (`id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `push_deliveries` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `occurrence_id` int(11) NOT NULL,
  `subscription_id` int(11) NOT NULL,
  `status` varchar(16) NOT NULL,
  `attempts` int(11) NOT NULL DEFAULT 0,
  `updated_at_utc` datetime NOT NULL,
  `last_error` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_push_delivery` (`occurrence_id`,`subscription_id`),
  KEY `fk_push_delivery_sub` (`subscription_id`),
  CONSTRAINT `fk_push_delivery_occ` FOREIGN KEY (`occurrence_id`) REFERENCES `push_occurrences` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_push_delivery_sub` FOREIGN KEY (`subscription_id`) REFERENCES `push_subscriptions` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `push_occurrences` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `reminder_id` int(11) NOT NULL,
  `scheduled_at_utc` datetime NOT NULL,
  `status` varchar(16) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_push_occurrence` (`reminder_id`,`scheduled_at_utc`),
  CONSTRAINT `fk_push_occ_reminder` FOREIGN KEY (`reminder_id`) REFERENCES `task_reminders` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `push_subscriptions` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `endpoint_hash` char(64) NOT NULL,
  `endpoint` text NOT NULL,
  `p256dh` varchar(128) NOT NULL,
  `auth_key` varchar(128) NOT NULL,
  `device_name` varchar(100) NOT NULL,
  `scope_path` varchar(255) NOT NULL,
  `origin` varchar(255) NOT NULL,
  `active` tinyint(1) NOT NULL DEFAULT 1,
  `expires_at_utc` datetime DEFAULT NULL,
  `created_at_utc` datetime NOT NULL,
  `updated_at_utc` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_push_endpoint` (`endpoint_hash`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `recurring_task_runs` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `task_id` int(11) NOT NULL,
  `executed_at` datetime NOT NULL,
  `previous_due_date` date DEFAULT NULL,
  `next_due_date` date DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `idx_recurring_task_runs_task` (`task_id`),
  KEY `idx_recurring_task_runs_executed_at` (`executed_at`),
  CONSTRAINT `fk_recurring_task_runs_task` FOREIGN KEY (`task_id`) REFERENCES `tasks` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS `reminder_deliveries` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `reminder_id` int(11) NOT NULL,
  `scheduled_at_utc` datetime NOT NULL,
  `status` varchar(16) NOT NULL,
  `attempts` int(11) NOT NULL DEFAULT 0,
  `updated_at_utc` datetime NOT NULL,
  `last_error` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_reminder_occurrence` (`reminder_id`,`scheduled_at_utc`),
  KEY `idx_reminder_delivery_status` (`status`),
  CONSTRAINT `fk_delivery_reminder` FOREIGN KEY (`reminder_id`) REFERENCES `task_reminders` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `reminder_worker_status` (
  `id` int(11) NOT NULL,
  `last_run_utc` datetime NOT NULL,
  `last_error` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `role_alert_deliveries` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `role` varchar(32) NOT NULL,
  `task_id` int(11) NOT NULL,
  `scheduled_at_utc` datetime NOT NULL,
  `target` varchar(40) NOT NULL,
  `status` varchar(16) NOT NULL,
  `attempts` int(11) NOT NULL DEFAULT 0,
  `updated_at_utc` datetime NOT NULL,
  `last_error` varchar(255) DEFAULT NULL,
  `read_at_utc` datetime DEFAULT NULL,
  `dismissed_at_utc` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_role_alert` (`role`,`task_id`,`scheduled_at_utc`,`target`),
  KEY `idx_role_alert_app` (`target`,`status`,`updated_at_utc`),
  KEY `fk_role_alert_task` (`task_id`),
  CONSTRAINT `fk_role_alert_task` FOREIGN KEY (`task_id`) REFERENCES `tasks` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `schema_migrations` (
  `version` char(4) NOT NULL,
  `name` varchar(255) NOT NULL,
  `applied_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`version`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `subtasks` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `task_id` int(11) NOT NULL,
  `title` varchar(500) NOT NULL,
  `description` text DEFAULT NULL,
  `due_date` date DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `completed_at` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_subtasks_task` (`task_id`),
  KEY `idx_subtasks_due` (`due_date`),
  KEY `idx_subtasks_completed` (`completed_at`),
  CONSTRAINT `fk_subtasks_task` FOREIGN KEY (`task_id`) REFERENCES `tasks` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `tag_locations` (
  `tag_id` int(11) NOT NULL,
  `latitude` double NOT NULL,
  `longitude` double NOT NULL,
  `radius_m` double NOT NULL,
  PRIMARY KEY (`tag_id`),
  CONSTRAINT `fk_tag_location_tag` FOREIGN KEY (`tag_id`) REFERENCES `tags` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `tags` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `type_id` int(11) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_tag_name` (`name`),
  KEY `fk_tags_type` (`type_id`),
  CONSTRAINT `fk_tags_type` FOREIGN KEY (`type_id`) REFERENCES `TagsType` (`id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `task_reminders` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `task_id` int(11) NOT NULL,
  `kind` varchar(16) NOT NULL,
  `fixed_at_utc` datetime DEFAULT NULL,
  `offset_minutes` int(11) DEFAULT NULL,
  `date_only_time` time DEFAULT NULL,
  `created_at_utc` datetime NOT NULL,
  `send_telegram` tinyint(1) NOT NULL DEFAULT 1,
  `send_browser` tinyint(1) NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  KEY `idx_reminders_task` (`task_id`),
  CONSTRAINT `fk_reminders_task` FOREIGN KEY (`task_id`) REFERENCES `tasks` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `task_tags` (
  `task_id` int(11) NOT NULL,
  `tag_id` int(11) NOT NULL,
  PRIMARY KEY (`task_id`,`tag_id`),
  KEY `idx_tasktags_tag` (`tag_id`),
  CONSTRAINT `fk_tasktags_tag` FOREIGN KEY (`tag_id`) REFERENCES `tags` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_tasktags_task` FOREIGN KEY (`task_id`) REFERENCES `tasks` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `tasks` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `project_id` int(11) DEFAULT NULL,
  `folder_id` int(11) DEFAULT NULL,
  `title` varchar(500) NOT NULL,
  `notes` text DEFAULT NULL,
  `location` varchar(1024) DEFAULT NULL,
  `due_date` date DEFAULT NULL,
  `due_time` time DEFAULT NULL,
  `start_date` date DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `completed_at` datetime DEFAULT NULL,
  `last_completed_at` datetime DEFAULT NULL,
  `recurrence_rule` varchar(255) DEFAULT NULL,
  `max_occurrences` int(11) DEFAULT NULL,
  `priority` tinyint(4) DEFAULT NULL,
  `archived` tinyint(1) NOT NULL DEFAULT 0,
  `archived_at` datetime DEFAULT NULL,
  `deleted_at` datetime DEFAULT NULL,
  `deleted_prev_archived` tinyint(1) NOT NULL DEFAULT 0,
  `google_calendar_id` varchar(255) DEFAULT NULL,
  `google_event_id` varchar(255) DEFAULT NULL,
  `google_event_etag` varchar(255) DEFAULT NULL,
  `calendar_sync_state` varchar(40) NOT NULL DEFAULT 'none',
  `calendar_sync_ignored` tinyint(1) NOT NULL DEFAULT 0,
  `calendar_sync_error` text DEFAULT NULL,
  `calendar_last_synced_hash` char(64) DEFAULT NULL,
  `calendar_last_synced_at` datetime DEFAULT NULL,
  `calendar_local_changed_at` datetime DEFAULT NULL,
  `calendar_remote_updated_at` datetime DEFAULT NULL,
  `calendar_conflict_payload` longtext DEFAULT NULL,
  `calendar_conflict_at` datetime DEFAULT NULL,
  `sort_order` int(11) DEFAULT NULL,
  `kanban_status` varchar(20) NOT NULL DEFAULT 'inbox',
  `project_board_status` varchar(80) DEFAULT NULL,
  `project_board_order` int(11) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_tasks_project` (`project_id`),
  KEY `idx_tasks_due` (`due_date`),
  KEY `idx_tasks_completed` (`completed_at`),
  KEY `idx_tasks_folder` (`folder_id`),
  KEY `idx_tasks_archived` (`archived`),
  KEY `idx_tasks_archived_at` (`archived_at`),
  KEY `idx_tasks_google_event_id` (`google_event_id`),
  KEY `idx_tasks_calendar_sync_state` (`calendar_sync_state`),
  KEY `idx_tasks_priority` (`priority`),
  KEY `idx_tasks_deleted_at` (`deleted_at`),
  KEY `idx_sort_order` (`project_id`,`sort_order`),
  KEY `idx_tasks_start_date` (`start_date`),
  FULLTEXT KEY `ftx_tasks_title_notes` (`title`,`notes`),
  CONSTRAINT `fk_tasks_folder` FOREIGN KEY (`folder_id`) REFERENCES `folders` (`id`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `fk_tasks_project` FOREIGN KEY (`project_id`) REFERENCES `projects` (`id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS `tasks_priority_backup_20260324_131748` (
  `id` int(11) NOT NULL DEFAULT 0,
  `priority` tinyint(4) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `completed_at` datetime DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS `tasks_priority_backup_20260324_131932` (
  `id` int(11) NOT NULL DEFAULT 0,
  `priority` tinyint(4) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `completed_at` datetime DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS `weekly_reviews` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `started_at` datetime NOT NULL,
  `finished_at` datetime DEFAULT NULL,
  `checked_blocks` varchar(255) NOT NULL DEFAULT '',
  PRIMARY KEY (`id`),
  KEY `idx_weekly_reviews_finished` (`finished_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `task_events` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `task_id` int(11) NOT NULL,
  `event_type` varchar(20) NOT NULL,
  `old_value` varchar(64) DEFAULT NULL,
  `new_value` varchar(64) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `idx_task_events_task` (`task_id`,`created_at`),
  KEY `idx_task_events_type` (`event_type`,`created_at`),
  CONSTRAINT `fk_task_events_task` FOREIGN KEY (`task_id`) REFERENCES `tasks` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

SET FOREIGN_KEY_CHECKS=1;

INSERT IGNORE INTO `schema_migrations` (`version`, `name`) VALUES
('0001','baseline'),
('0002','push_subscription_expiry'),
('0003','revisiones_semanales'),
('0004','avisos_por_etiqueta'),
('0005','borrar_notificaciones'),
('0006','fecha_inicio'),
('0007','eliminar_columnas_tablero_heredadas'),
('0008','registro_eventos_tareas'),
('0009','fecha_limite_proyectos');

-- Triggers de task_events (migrations/0008_registro_eventos_tareas.py, constante TRIGGERS).
DROP TRIGGER IF EXISTS `trg_task_events_tasks_ai`;
DELIMITER ;;
CREATE TRIGGER trg_task_events_tasks_ai AFTER INSERT ON tasks FOR EACH ROW
BEGIN
  INSERT INTO task_events (task_id, event_type, new_value) VALUES (NEW.id, 'created', CASE WHEN NEW.project_id IS NOT NULL THEN CONCAT('p:', NEW.project_id) WHEN NEW.folder_id IS NOT NULL THEN CONCAT('f:', NEW.folder_id) ELSE 'inbox' END);
END;;
DELIMITER ;

DROP TRIGGER IF EXISTS `trg_task_events_tasks_au`;
DELIMITER ;;
CREATE TRIGGER trg_task_events_tasks_au AFTER UPDATE ON tasks FOR EACH ROW
BEGIN
  DECLARE old_loc VARCHAR(32);
  DECLARE new_loc VARCHAR(32);
  SET old_loc = CASE WHEN OLD.project_id IS NOT NULL THEN CONCAT('p:', OLD.project_id) WHEN OLD.folder_id IS NOT NULL THEN CONCAT('f:', OLD.folder_id) ELSE 'inbox' END;
  SET new_loc = CASE WHEN NEW.project_id IS NOT NULL THEN CONCAT('p:', NEW.project_id) WHEN NEW.folder_id IS NOT NULL THEN CONCAT('f:', NEW.folder_id) ELSE 'inbox' END;
  IF NOT (old_loc <=> new_loc) THEN
    INSERT INTO task_events (task_id, event_type, old_value, new_value) VALUES (NEW.id, 'moved', old_loc, new_loc);
  END IF;
  IF NOT (OLD.due_date <=> NEW.due_date) THEN
    INSERT INTO task_events (task_id, event_type, old_value, new_value)
    VALUES (NEW.id, 'due_changed', OLD.due_date, NEW.due_date);
  END IF;
  IF OLD.completed_at IS NULL AND NEW.completed_at IS NOT NULL THEN
    INSERT INTO task_events (task_id, event_type, new_value) VALUES (NEW.id, 'completed', NEW.completed_at);
  ELSEIF OLD.completed_at IS NOT NULL AND NEW.completed_at IS NULL THEN
    INSERT INTO task_events (task_id, event_type, old_value) VALUES (NEW.id, 'reopened', OLD.completed_at);
  END IF;
END;;
DELIMITER ;

DROP TRIGGER IF EXISTS `trg_task_events_runs_ai`;
DELIMITER ;;
CREATE TRIGGER trg_task_events_runs_ai AFTER INSERT ON recurring_task_runs FOR EACH ROW
BEGIN
  INSERT INTO task_events (task_id, event_type, old_value, new_value)
  VALUES (NEW.task_id, 'run', NEW.previous_due_date, NEW.next_due_date);
END;;
DELIMITER ;
