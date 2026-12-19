import { PrismaClient } from "@prisma/client";

const prisma = new PrismaClient();

async function main() {
  const influencers = [
    { referralId: "INF001", name: "Influencer A" },
    { referralId: "INF002", name: "Influencer B" },
    { referralId: "INF003", name: "Influencer C" },
    { referralId: "INF004", name: "Influencer D" },
    { referralId: "INF005", name: "Influencer E" },
    { referralId: "INF006", name: "Influencer F" },
    { referralId: "INF007", name: "Influencer G" },
    { referralId: "INF008", name: "Influencer H" },
    { referralId: "INF009", name: "Influencer I" },
    { referralId: "INF010", name: "Influencer J" },
    { referralId: "INF011", name: "Influencer K" },
    { referralId: "INF012", name: "Influencer L" },
    { referralId: "INF013", name: "Influencer M" },
    { referralId: "INF014", name: "Influencer N" },
    { referralId: "INF015", name: "Influencer O" },
  ];

  for (const influencer of influencers) {
    await prisma.influencer.upsert({
      where: { referralId: influencer.referralId },
      update: { name: influencer.name, active: true },
      create: influencer,
    });
  }

  const products = [
    {
      sku: "MAH-UREA-45",
      name: "Mahadhan Urea 45kg",
      keywords: "mahadhan urea,urea 45",
      pointsPerUnit: 25,
    },
    {
      sku: "MAH-NPK-50",
      name: "Mahadhan NPK 50kg",
      keywords: "mahadhan npk,npk 12:32:16,npk",
      pointsPerUnit: 40,
    },
    {
      sku: "MAH-DAP-50",
      name: "Mahadhan DAP 50kg",
      keywords: "mahadhan dap,dap 50,diammonium",
      pointsPerUnit: 35,
    },
    {
      sku: "MAH-SSP-50",
      name: "Mahadhan SSP 50kg",
      keywords: "mahadhan ssp,ssp,single super",
      pointsPerUnit: 20,
    },
  ];

  for (const product of products) {
    await prisma.product.upsert({
      where: { sku: product.sku },
      update: product,
      create: product,
    });
  }
}

main()
  .then(async () => {
    await prisma.$disconnect();
  })
  .catch(async (error) => {
    console.error(error);
    await prisma.$disconnect();
    process.exit(1);
  });
