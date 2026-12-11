DROP TABLE IF EXISTS `vehicle_model`;

CREATE TABLE `vehicle_model` (
	`vehicle_model_code`	int	NOT NULL,
	`vehicle_model_name`	varchar(100)	NULL,
	`min_price`	int	NULL,
	`max_price`	int	NULL,
	`fuel_type`	varchar(100)	NULL,
	`fuel_effciency`	varchar(100)	NULL,
	`min_cc`	int	NULL,
	`max_cc`	int	NULL,
	`vehicle_image`	varchar(1000)	NULL,
	`brand_code`	int	NOT NULL,
	`segment_code`	int	NOT NULL
);

DROP TABLE IF EXISTS `brand`;

CREATE TABLE `brand` (
	`brand_code`	int	NOT NULL,
	`brand_name`	varchar(100)	NOT NULL,
	`brand_from`	char(1)	NOT NULL
);

DROP TABLE IF EXISTS `ranking`;

CREATE TABLE `ranking` (
	`year`	int	NOT NULL,
	`month`	int	NOT NULL,
	`vehicle_model_code`	int	NOT NULL,
	`sales_qty`	VARCHAR(255)	NULL
);

DROP TABLE IF EXISTS `segment`;

CREATE TABLE `segment` (
	`segment_code`	int	NOT NULL,
	`segment_name`	varchar(100)	NOT NULL
);

DROP TABLE IF EXISTS `faq`;

CREATE TABLE `faq` (
	`faq_code`	int	NOT NULL,
	`catregory`	varchar(100)	NULL,
	`title`	varchar(1000)	NULL,
	`description`	varchar(3000)	NULL,
	`brand_code`	int	NOT NULL
);

ALTER TABLE `vehicle_model` ADD CONSTRAINT `PK_VEHICLE_MODEL` PRIMARY KEY (
	`vehicle_model_code`
);

ALTER TABLE `brand` ADD CONSTRAINT `PK_BRAND` PRIMARY KEY (
	`brand_code`
);

ALTER TABLE `ranking` ADD CONSTRAINT `PK_RANKING` PRIMARY KEY (
	`year`,
	`month`,
	`vehicle_model_code`
);

ALTER TABLE `segment` ADD CONSTRAINT `PK_SEGMENT` PRIMARY KEY (
	`segment_code`
);

ALTER TABLE `faq` ADD CONSTRAINT `PK_FAQ` PRIMARY KEY (
	`faq_code`
);

ALTER TABLE `vehicle_model` ADD CONSTRAINT `FK_brand_TO_vehicle_model_1` FOREIGN KEY (
	`brand_code`
)
REFERENCES `brand` (
	`brand_code`
);

ALTER TABLE `vehicle_model` ADD CONSTRAINT `FK_segment_TO_vehicle_model_1` FOREIGN KEY (
	`segment_code`
)
REFERENCES `segment` (
	`segment_code`
);

ALTER TABLE `ranking` ADD CONSTRAINT `FK_vehicle_model_TO_ranking_1` FOREIGN KEY (
	`vehicle_model_code`
)
REFERENCES `vehicle_model` (
	`vehicle_model_code`
);

ALTER TABLE `faq` ADD CONSTRAINT `FK_brand_TO_faq_1` FOREIGN KEY (
	`brand_code`
)
REFERENCES `brand` (
	`brand_code`
);



