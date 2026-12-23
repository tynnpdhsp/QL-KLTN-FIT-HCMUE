import { AssignedList } from "../components/forms/AssignedList";

export function OutlineMinutes() {
  return (
    <AssignedList
      title="Biên bản thông qua đề cương"
      time="Thời gian họp"
      source="outlines/assigned"
      page="/outline-minutes"
      empty="Chưa có đề cương nào được gán cho hội đồng của bạn"
    />
  );
}
