export const benefits = [
  { title: "Naik ke Premium otomatis", desc: "Aktif permanen sejak pembelian token pertama." },
  { title: "Naskah hingga 15 MB", desc: "Periksa naskah penuh tanpa batas 2.500 kata." },
  { title: "Sertifikat PDF ber-QR", desc: "Unduh laporan resmi dengan verifikasi QR publik." },
  { title: "Asisten AI penuh", desc: "Konsultasi sitasi dan parafrase tanpa batas trial." },
];

export const usages = [
  { badge: "1 token per 2.500 kata", title: "Pemeriksaan naskah", desc: "Maksimal 5 token per dokumen, sepanjang apa pun naskahnya." },
  { badge: "1 token per 10 interaksi", title: "Asisten AI dan parafrase", desc: "Parafrase satu halaman penuh dihitung setara 5 interaksi, jadi 1 token untuk 2 halaman." },
  { badge: "Tanpa kedaluwarsa", title: "Saldo tersimpan", desc: "Token hanya terpotong saat dipakai." },
];

export const compareRows = [
  { label: "Batas naskah", free: "Maks. 2.500 kata", premium: "Hingga 15 MB" },
  { label: "Sertifikat PDF ber-QR", free: "Tidak tersedia", premium: "Tersedia" },
  { label: "Ekspor revisi DOCX/PDF", free: "Tidak tersedia", premium: "Tersedia" },
  { label: "Asisten AI dan parafrase", free: "3x percobaan", premium: "10 interaksi per token" },
];

export const guideSections = [
  { key: "benefits", title: "Keuntungan Premium" },
  { key: "usages", title: "Cara hitung token" },
  { key: "compare", title: "Gratis dan Premium" },
] as const;
