import { AssignedList } from "../components/forms/AssignedList";

export function BallotMinutes() {
  return (
    <AssignedList
      title="Biên bản kiểm phiếu"
      time="Thời gian bảo vệ"
      source="ballots"
      page="/ballots"
      empty="Bạn chưa làm thư ký ban kiểm phiếu của hội đồng nào"
    />
  );
}
