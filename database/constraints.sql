CREATE UNIQUE INDEX "một đợt mỗi năm học" ON "Đợt khóa luận" ("năm học");
CREATE UNIQUE INDEX "một tài khoản mỗi email" ON "Người dùng" (lower("email"));
CREATE UNIQUE INDEX "một SV mỗi mã số" ON "SV" ("mã số");
