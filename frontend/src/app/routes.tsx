import {
  BookOpenCheck,
  CalendarClock,
  CalendarPlus,
  CalendarRange,
  ClipboardCheck,
  ClipboardList,
  Coins,
  FilePen,
  FilePenLine,
  FileText,
  FileUp,
  House,
  LibraryBig,
  ListChecks,
  type LucideIcon,
  MessageSquareText,
  ScanSearch,
  ScrollText,
  SlidersHorizontal,
  SquareCheckBig,
  Tags,
  TrendingUp,
  UserRound,
  Users as UsersIcon,
  UsersRound,
} from "lucide-react";
import type { ReactNode } from "react";
import type { Me, RoleName } from "../model/user";
import { ApprovalDetail } from "../pages/ApprovalDetail";
import { Approvals } from "../pages/Approvals";
import { BallotMinutes } from "../pages/BallotMinutes";
import { BallotMinutesDetail } from "../pages/BallotMinutesDetail";
import { Catalogs } from "../pages/Catalogs";
import { Extension } from "../pages/Extension";
import { Home } from "../pages/Home";
import { Meetings } from "../pages/Meetings";
import { MyForms } from "../pages/MyForms";
import { MyProgress } from "../pages/MyProgress";
import { MyThesis } from "../pages/MyThesis";
import { MyTopics } from "../pages/MyTopics";
import { OpenTopics } from "../pages/OpenTopics";
import { Outline } from "../pages/Outline";
import { OutlineCouncilDetail } from "../pages/OutlineCouncilDetail";
import { OutlineCouncils } from "../pages/OutlineCouncils";
import { OutlineMinutes } from "../pages/OutlineMinutes";
import { OutlineMinutesDetail } from "../pages/OutlineMinutesDetail";
import { OutlineReviewDetail } from "../pages/OutlineReviewDetail";
import { OutlineReviews } from "../pages/OutlineReviews";
import { PeriodDetail } from "../pages/PeriodDetail";
import { Periods } from "../pages/Periods";
import { Profile } from "../pages/Profile";
import { Progress } from "../pages/Progress";
import { ProgressDetail } from "../pages/ProgressDetail";
import { Registration } from "../pages/Registration";
import { Regulations } from "../pages/Regulations";
import { Remuneration } from "../pages/Remuneration";
import { Scans } from "../pages/Scans";
import { TopicChange } from "../pages/TopicChange";
import { TopicReviews } from "../pages/TopicReviews";
import { Users } from "../pages/Users";

export interface Page {
  path: string;
  label: string;
  icon: LucideIcon;
  group: "Cá nhân" | "Đề tài" | "Khóa luận" | "Duyệt và xác nhận" | "Theo dõi" | "Hội đồng" | "Quản lý" | "Thiết lập";
  visible: (me: Me) => boolean;
  element: ReactNode;
  detail?: ReactNode;
  unlisted?: boolean;
}

const has =
  (...roles: RoleName[]) =>
  (me: Me) =>
    roles.some((role) => me.roles.includes(role));

export const PAGES: Page[] = [
  { path: "/", label: "Trang chủ", icon: House, group: "Cá nhân", visible: () => true, element: <Home /> },
  { path: "/topics", label: "Danh sách đề tài", icon: LibraryBig, group: "Đề tài", visible: has("SV"), element: <OpenTopics /> },
  { path: "/registration", label: "Phiếu đăng ký", icon: FilePen, group: "Đề tài", visible: has("SV"), element: <Registration /> },
  { path: "/topic-change", label: "Thay đổi đề tài", icon: FilePenLine, group: "Đề tài", visible: has("SV"), element: <TopicChange /> },
  { path: "/outline", label: "Đề cương", icon: FileText, group: "Khóa luận", visible: has("SV"), element: <Outline /> },
  { path: "/my-progress", label: "Báo cáo tiến độ", icon: TrendingUp, group: "Khóa luận", visible: has("SV"), element: <MyProgress /> },
  { path: "/thesis", label: "Nộp khóa luận", icon: FileUp, group: "Khóa luận", visible: has("SV"), element: <MyThesis /> },
  { path: "/extension", label: "Đơn gia hạn", icon: CalendarPlus, group: "Khóa luận", visible: has("SV"), element: <Extension /> },
  { path: "/my-forms", label: "Biểu mẫu đã gửi", icon: ListChecks, group: "Cá nhân", visible: has("SV"), element: <MyForms /> },
  { path: "/my-topics", label: "Đề tài của tôi", icon: ClipboardList, group: "Cá nhân", visible: has("GV"), element: <MyTopics /> },
  {
    path: "/topic-reviews",
    label: "Duyệt đề tài",
    icon: SquareCheckBig,
    group: "Duyệt và xác nhận",
    visible: has("Bộ môn"),
    element: <TopicReviews />,
  },
  {
    path: "/approvals",
    label: "Xác nhận biểu mẫu",
    icon: ClipboardCheck,
    group: "Duyệt và xác nhận",
    visible: has("GV", "Bộ môn", "BCN Khoa"),
    element: <Approvals />,
    detail: <ApprovalDetail />,
  },
  {
    path: "/progress",
    label: "Tiến độ SV",
    icon: TrendingUp,
    group: "Theo dõi",
    visible: has("GV", "Bộ môn", "BCN Khoa"),
    element: <Progress />,
    detail: <ProgressDetail />,
  },
  { path: "/meetings", label: "Lịch họp", icon: CalendarClock, group: "Hội đồng", visible: has("SV", "GV"), element: <Meetings /> },
  {
    path: "/outline-reviews",
    label: "Nhận xét đề cương",
    icon: MessageSquareText,
    group: "Hội đồng",
    visible: (me) => me.duties.outline_member,
    element: <OutlineReviews />,
    detail: <OutlineReviewDetail />,
  },
  {
    path: "/outline-minutes",
    label: "Biên bản đề cương",
    icon: ScrollText,
    group: "Hội đồng",
    visible: (me) => me.duties.outline_secretary,
    element: <OutlineMinutes />,
    detail: <OutlineMinutesDetail />,
  },
  {
    path: "/ballots",
    label: "Biên bản kiểm phiếu",
    icon: BookOpenCheck,
    group: "Hội đồng",
    visible: (me) => me.duties.ballot_secretary,
    element: <BallotMinutes />,
    detail: <BallotMinutesDetail />,
  },
  {
    path: "/periods",
    label: "Đợt khóa luận",
    icon: CalendarRange,
    group: "Quản lý",
    visible: has("Quản trị"),
    element: <Periods />,
    detail: <PeriodDetail />,
  },
  {
    path: "/outline-councils",
    label: "Hội đồng đề cương",
    icon: UsersIcon,
    group: "Hội đồng",
    visible: has("Quản trị"),
    element: <OutlineCouncils />,
    detail: <OutlineCouncilDetail />,
  },
  { path: "/scans", label: "Kết quả quét", icon: ScanSearch, group: "Quản lý", visible: has("Quản trị"), element: <Scans /> },
  {
    path: "/remuneration",
    label: "Thống kê thù lao",
    icon: Coins,
    group: "Quản lý",
    visible: has("Quản trị", "BCN Khoa", "Thư ký khoa"),
    element: <Remuneration />,
  },
  { path: "/users", label: "Tài khoản", icon: UsersRound, group: "Thiết lập", visible: has("Quản trị"), element: <Users /> },
  { path: "/catalogs", label: "Danh mục", icon: Tags, group: "Thiết lập", visible: has("Quản trị"), element: <Catalogs /> },
  { path: "/regulations", label: "Mức quy định", icon: SlidersHorizontal, group: "Thiết lập", visible: has("Quản trị"), element: <Regulations /> },
  { path: "/profile", label: "Thông tin cá nhân", icon: UserRound, group: "Cá nhân", visible: has("SV", "GV"), element: <Profile />, unlisted: true },
];

export const pagesFor = (me: Me) => PAGES.filter((page) => page.visible(me));
