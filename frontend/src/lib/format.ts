const numbers = new Intl.NumberFormat("fa-IR");
const dates = new Intl.DateTimeFormat("fa-IR-u-ca-persian", { dateStyle: "medium", timeZone: "Asia/Tehran" });

export const number = (value: number) => numbers.format(value);
export const tomans = (value: number) => `${number(value)} تومان`;
export const jalali = (value: string) => dates.format(new Date(value));
