import { type FormDetail, isEditable } from "../../model/form";
import { longDate } from "../../utils/format";
import { Line, Pair, SignCell, SignedDay, SignGrid, Text } from "./Paper";
import { authorOf, awaits, levelsOf, type PaperProps, signersOf } from "./signers";

export function StudentLines({ student }: { student: FormDetail["student"] }) {
  return (
    <>
      <Line>
        Họ và tên sinh viên <i>(viết chữ in hoa)</i>: {student.name.toLocaleUpperCase("vi")}
      </Line>
      <Pair>
        <Text>Sinh ngày {longDate(student.birthday)}</Text>
        <Line>Nơi sinh: {student.birthplace}</Line>
        <Line>Chương trình đào tạo {student.major}</Line>
        <Line>Mã sinh viên: {student.code}</Line>
      </Pair>
      <Line>Địa chỉ liên lạc: {student.address}</Line>
      <Pair>
        <Line>Điện thoại: {student.phone}</Line>
        <Line>E-mail: {student.email}</Line>
      </Pair>
    </>
  );
}

export function dayOf(form: FormDetail): string {
  return longDate(isEditable(form) ? null : form.submitted_at);
}

export function Opinions({ form, draft }: PaperProps) {
  const guides = levelsOf(form, "GVHD chính", "GVHD phụ");
  const department = levelsOf(form, "Bộ môn");
  const dean = levelsOf(form, "BCN Khoa");
  return (
    <>
      <SignedDay>{dayOf(form)}</SignedDay>
      <SignGrid>
        <SignCell title="Ý kiến của người hướng dẫn" signers={signersOf(guides)} active={awaits(form, guides)} draft={draft} />
        <SignCell title="Sinh viên" signers={authorOf(form, form.student.name)} />
        <SignCell title="Ý kiến của Bộ môn" signers={signersOf(department)} active={awaits(form, department)} draft={draft} />
        <SignCell title="Ý kiến của Khoa" signers={signersOf(dean)} active={awaits(form, dean)} draft={draft} />
      </SignGrid>
    </>
  );
}
