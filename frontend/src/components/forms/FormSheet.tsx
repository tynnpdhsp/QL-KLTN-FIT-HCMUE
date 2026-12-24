import type { ReactNode } from "react";
import { type FormDetail, filePath } from "../../model/form";
import { date } from "../../utils/format";
import { FactStrip } from "../FactStrip";
import { FileLink } from "../files";

const FILE_LABELS: Record<string, string> = { transcript: "Bảng điểm", docx: "Tệp .docx", pdf: "Tệp .pdf" };

interface SectionProps {
  title: string;
  extra?: ReactNode;
  children: ReactNode;
}

export function Section({ title, extra, children }: SectionProps) {
  return (
    <section className="border-t border-line-soft px-4 py-5 first:border-t-0 sm:px-6">
      <div className="mb-3.5 flex min-h-7 flex-wrap items-center gap-3">
        <h2 className="mr-auto font-serif text-xl font-semibold">{title}</h2>
        {extra}
      </div>
      {children}
    </section>
  );
}

interface SheetProps {
  form: FormDetail;
  topicExtra?: ReactNode;
  hideFiles?: boolean;
  children?: ReactNode;
}

export function FormSheet({ form, topicExtra, hideFiles, children }: SheetProps) {
  const { student, topic } = form;
  return (
    <div className="min-w-0 rounded-panel border border-line-soft">
      <Section title="Sinh viên">
        <FactStrip
          items={[
            { label: "Họ và tên", value: <span className="font-medium">{student.name}</span> },
            { label: "Mã số SV", value: student.code },
            { label: "Ngành", value: student.major },
            { label: "Ngày sinh", value: date(student.birthday) },
            { label: "Nơi sinh", value: student.birthplace },
            { label: "Điện thoại", value: student.phone },
            { label: "Email", value: student.email },
            { label: "Địa chỉ liên lạc", value: student.address, double: true },
          ]}
        />
      </Section>
      <Section title="Đề tài" extra={topicExtra}>
        <FactStrip
          items={[
            { label: "Tên đề tài", value: <span className="font-medium">{topic.title}</span>, wide: true },
            { label: "Mô tả", value: <span className="whitespace-pre-line">{topic.description}</span>, wide: true },
            { label: "Bộ môn phụ trách", value: topic.department, wide: true },
          ]}
        />
      </Section>
      {form.supervisors.map((item) => (
        <Section key={item.role} title={item.role}>
          <FactStrip
            items={[
              { label: "Họ và tên", value: <span className="font-medium">{item.name}</span> },
              { label: "Học vị", value: item.degree },
              { label: "Điện thoại", value: item.phone },
              { label: "Email", value: item.email },
              { label: "Đơn vị công tác", value: item.workplace, double: true },
            ]}
          />
        </Section>
      ))}
      {!hideFiles && form.files.length > 0 && (
        <Section title="Tệp">
          <FactStrip
            items={form.files.map((file) => ({
              label: FILE_LABELS[file.key] ?? `${form.code} đã ký`,
              value: <FileLink href={filePath(form, file)} name={file.name} />,
            }))}
          />
        </Section>
      )}
      {children}
    </div>
  );
}
