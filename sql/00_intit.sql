-- # root 계정 선택 후 database car_comparison_rev 만들기

-- # 새로운 database(schema) 생성 (database는 data가 저장된 파일)
create database car_comparison_rev;
-- # create schema car_comparison_rev;

-- # car_comparison_rev 데이터베이스 만들어진거 확인
show databases;

-- # skn_ai계정에게 car_comparison_rev 데이터베이스 사용권한을 부여
grant all privileges on car_comparison_rev.* to skn_ai@'%';

-- # skn_ai계정 부여 권한 확인
show grants for skn_ai@'%';

-- # 데이터베이스 오류시 주석 삭제 후 초기화하기
-- DROP DATABASE car_comparison_rev; 