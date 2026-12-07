export const benefits = [
  { title: "Naik ke Premium otomatis", desc: "Aktif permanen sejak pembelian token pertama." },
  { title: "Naskah hingga 15 MB", desc: "Periksa naskah penuh tanpa batas 2.500 kata." },
  { title: "Sertifikat PDF ber-QR", desc: "Unduh laporan resmi dengan verifikasi QR publik." },
  { title: "Parafrase AI penuh", desc: "Parafrase kalimat dan paragraf tanpa batas trial." },
];

export const usages = [
  { badge: "1 token per 2.500 kata", title: "Pemeriksaan naskah", desc: "Maksimal 5 token per dokumen, sepanjang apa pun naskahnya." },
  { badge: "1 token per 10 interaksi", title: "Parafrase AI", desc: "Parafrase kalimat atau paragraf memakai jatah 10 interaksi per 1 token." },
  { badge: "Tanpa kedaluwarsa", title: "Saldo tersimpan", desc: "Token hanya terpotong saat dipakai." },
];

export const compareRows = [
  { label: "Batas naskah", free: "Maks. 2.500 kata", premium: "Hingga 15 MB" },
  { label: "Sertifikat PDF ber-QR", free: "Tidak tersedia", premium: "Tersedia" },
  { label: "Ekspor revisi DOCX/PDF", free: "Tidak tersedia", premium: "Tersedia" },
  { label: "Parafrase AI", free: "3x percobaan", premium: "10 interaksi per token" },
];

export const guideSections = [
  { key: "benefits", title: "Keuntungan Premium" },
  { key: "usages", title: "Cara hitung token" },
  { key: "compare", title: "Gratis dan Premium" },
] as const;
